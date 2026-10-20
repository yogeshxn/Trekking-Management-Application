import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

_original_database_uri = os.environ.get('TMA_DATABASE_URI')
_test_database_directory = tempfile.TemporaryDirectory()
os.environ['TMA_DATABASE_URI'] = (
    f"sqlite:///{(Path(_test_database_directory.name) / 'test.db').as_posix()}"
)

from app import app, initialize_database
from flask_jwt_extended import create_access_token
from models import Booking, Staff, Trek, User, db
from werkzeug.security import generate_password_hash


class TrekkingApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config.update(
            TESTING=True,
            JWT_SECRET_KEY='test-secret-key-with-at-least-thirty-two-bytes',
        )

    def setUp(self):
        self.app_context = app.app_context()
        self.app_context.push()
        db.session.remove()
        db.drop_all()
        db.create_all()
        initialize_database()
        self.client = app.test_client()

        self.admin = User(
            username='admin-test',
            email='admin@example.test',
            password=generate_password_hash('admin-password'),
            role='admin',
        )
        self.trekker = User(
            username='walker',
            email='walker@example.test',
            password=generate_password_hash('walker-password'),
            role='trekker',
        )
        self.other_trekker = User(
            username='another-walker',
            email='another@example.test',
            password=generate_password_hash('other-password'),
            role='trekker',
        )
        self.staff_user = User(
            username='guide',
            email='guide@example.test',
            password=generate_password_hash('guide-password'),
            role='staff',
        )
        db.session.add_all([self.admin, self.trekker, self.other_trekker, self.staff_user])
        db.session.flush()

        self.trek = Trek(
            name='Cedar Ridge',
            location='North Range',
            description='A forest route to the ridge.',
            difficulty='Moderate',
            duration=2,
            available_slots=2,
            status='Open',
            start_date=date.today() + timedelta(days=30),
            end_date=date.today() + timedelta(days=31),
        )
        db.session.add(self.trek)
        db.session.flush()
        self.staff = Staff(
            user_id=self.staff_user.id,
            name='Taylor Guide',
            phone='555-0110',
            assigned_trek=self.trek.id,
        )
        db.session.add(self.staff)
        db.session.flush()
        self.trek.assigned_staff_id = self.staff.id
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    @classmethod
    def tearDownClass(cls):
        with app.app_context():
            db.session.remove()
            db.engine.dispose()
        _test_database_directory.cleanup()
        if _original_database_uri is None:
            os.environ.pop('TMA_DATABASE_URI', None)
        else:
            os.environ['TMA_DATABASE_URI'] = _original_database_uri

    @staticmethod
    def auth_headers(user, role):
        token = create_access_token(identity=str(user.id), additional_claims={'role': role})
        return {'Authorization': f'Bearer {token}'}

    def test_public_registration_cannot_create_privileged_roles(self):
        response = self.client.post('/register', json={
            'username': 'new-walker',
            'email': 'new@example.test',
            'password': 'a-long-password',
            'role': 'admin',
        })

        self.assertEqual(response.status_code, 201)
        created = User.query.filter_by(username='new-walker').one()
        self.assertEqual(created.role, 'trekker')

    def test_trekker_can_browse_book_cancel_and_rebook(self):
        headers = self.auth_headers(self.trekker, 'trekker')
        response = self.client.get('/api/treks', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json[0]['name'], 'Cedar Ridge')
        self.assertEqual(response.json[0]['assigned_staff_name'], 'Taylor Guide')

        response = self.client.post(f'/api/treks/{self.trek.id}/bookings', headers=headers)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(db.session.get(Trek, self.trek.id).available_slots, 1)
        self.assertEqual(
            self.client.post(f'/api/treks/{self.trek.id}/bookings', headers=headers).status_code,
            409,
        )

        booking = Booking.query.filter_by(user_id=self.trekker.id, trek_id=self.trek.id).one()
        self.assertEqual(
            self.client.delete(f'/api/bookings/{booking.id}', headers=headers).status_code,
            200,
        )
        self.assertEqual(db.session.get(Trek, self.trek.id).available_slots, 2)
        self.assertEqual(
            self.client.post(f'/api/treks/{self.trek.id}/bookings', headers=headers).status_code,
            201,
        )

    def test_trekker_cannot_cancel_another_users_booking(self):
        booking = Booking(
            user_id=self.other_trekker.id,
            trek_id=self.trek.id,
            status='Booked',
        )
        db.session.add(booking)
        db.session.commit()

        response = self.client.delete(
            f'/api/bookings/{booking.id}',
            headers=self.auth_headers(self.trekker, 'trekker'),
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(db.session.get(Booking, booking.id).status, 'Booked')

    def test_staff_can_view_assigned_roster_and_update_status(self):
        booking = Booking(
            user_id=self.trekker.id,
            trek_id=self.trek.id,
            status='Booked',
        )
        db.session.add(booking)
        db.session.commit()
        headers = self.auth_headers(self.staff_user, 'staff')

        response = self.client.get('/api/staff/dashboard', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['trek']['name'], 'Cedar Ridge')
        self.assertEqual(response.json['participants'][0]['username'], 'walker')

        response = self.client.patch(
            f'/api/staff/treks/{self.trek.id}/status',
            headers=headers,
            json={'status': 'Completed'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(db.session.get(Trek, self.trek.id).status, 'Completed')
        self.assertEqual(db.session.get(Booking, booking.id).status, 'Completed')

    def test_admin_can_create_staff_account_and_assign_trek(self):
        headers = self.auth_headers(self.admin, 'admin')
        response = self.client.post('/api/admin/staff', headers=headers, json={
            'name': 'New Guide',
            'phone': '555-0120',
            'username': 'new-guide',
            'email': 'new-guide@example.test',
            'password': 'guide-password',
            'assigned_trek_id': self.trek.id,
        })
        self.assertEqual(response.status_code, 201)

        new_user = User.query.filter_by(username='new-guide').one()
        new_staff = Staff.query.filter_by(user_id=new_user.id).one()
        self.assertEqual(new_staff.assigned_trek, self.trek.id)
        self.assertEqual(db.session.get(Trek, self.trek.id).assigned_staff_id, new_staff.id)

        login_response = self.client.post('/admin-login', json={
            'username': 'new-guide',
            'password': 'guide-password',
            'role': 'staff',
        })
        self.assertEqual(login_response.status_code, 200)
        self.assertEqual(login_response.json['role'], 'staff')

    def test_role_mismatch_is_forbidden(self):
        response = self.client.get(
            '/api/admin/treks',
            headers=self.auth_headers(self.trekker, 'trekker'),
        )
        self.assertEqual(response.status_code, 403)


if __name__ == '__main__':
    unittest.main()
