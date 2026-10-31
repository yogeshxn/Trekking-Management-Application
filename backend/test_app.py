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
            INITIAL_ADMIN_USERNAME='bootstrap-admin',
            INITIAL_ADMIN_EMAIL='bootstrap-admin@example.test',
            INITIAL_ADMIN_PASSWORD='bootstrap-admin-password',
        )

    def setUp(self):
        self.app_context = app.app_context()
        self.app_context.push()
        db.session.remove()
        db.drop_all()
        db.create_all()
        initialize_database()
        self.client = app.test_client()

        self.admin = User.query.filter_by(role='admin').one()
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
        db.session.add_all([self.trekker, self.other_trekker, self.staff_user])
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

    def test_database_initialization_creates_exactly_one_programmatic_admin(self):
        admins = User.query.filter_by(role='admin').all()
        self.assertEqual(len(admins), 1)
        self.assertEqual(admins[0].username, 'bootstrap-admin')
        self.assertEqual(
            self.client.post('/admin-login', json={
                'username': 'bootstrap-admin',
                'password': 'bootstrap-admin-password',
                'role': 'admin',
            }).status_code,
            200,
        )

        initialize_database()
        self.assertEqual(User.query.filter_by(role='admin').count(), 1)

    def test_database_initialization_rejects_multiple_admins(self):
        extra_admin = User(
            username='extra-admin',
            email='extra-admin@example.test',
            password=generate_password_hash('another-admin-password'),
            role='admin',
        )
        db.session.add(extra_admin)
        db.session.commit()

        with self.assertRaisesRegex(RuntimeError, 'Multiple administrator accounts exist'):
            initialize_database()

    def test_admin_registration_is_forced_to_trekker_role(self):
        response = self.client.post('/register', json={
            'username': 'attempted-admin',
            'email': 'attempted-admin@example.test',
            'password': 'a-long-password',
            'role': 'admin',
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(User.query.filter_by(role='admin').count(), 1)
        self.assertEqual(User.query.filter_by(username='attempted-admin').one().role, 'trekker')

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

    def test_trekker_can_view_and_update_profile(self):
        headers = self.auth_headers(self.trekker, 'trekker')
        response = self.client.get('/api/profile', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {
            'username': 'walker',
            'email': 'walker@example.test',
        })

        response = self.client.patch('/api/profile', headers=headers, json={
            'username': 'new-walker',
            'email': 'NEW-WALKER@example.test',
            'password': 'new-walker-password',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['username'], 'new-walker')
        self.assertEqual(response.json['email'], 'new-walker@example.test')
        self.assertEqual(
            self.client.post('/admin-login', json={
                'username': 'new-walker',
                'password': 'new-walker-password',
                'role': 'trekker',
            }).status_code,
            200,
        )

    def test_profile_update_rejects_invalid_or_duplicate_details(self):
        headers = self.auth_headers(self.trekker, 'trekker')
        for payload in (
            {'email': 'not-an-email'},
            {'username': '  '},
            {'password': 'short'},
            {'password': None},
            {'role': 'admin'},
        ):
            response = self.client.patch('/api/profile', headers=headers, json=payload)
            self.assertEqual(response.status_code, 400)

        response = self.client.patch('/api/profile', headers=headers, json={
            'username': self.other_trekker.username,
        })
        self.assertEqual(response.status_code, 409)
        self.assertEqual(db.session.get(User, self.trekker.id).username, 'walker')

    def test_trekker_booking_list_includes_completed_and_cancelled_history(self):
        completed = Booking(
            user_id=self.trekker.id,
            trek_id=self.trek.id,
            status='Completed',
        )
        cancelled_trek = Trek(
            name='Willow Path',
            location='East Range',
            difficulty='Easy',
            duration=1,
            available_slots=3,
            status='Closed',
            start_date=date.today() + timedelta(days=60),
            end_date=date.today() + timedelta(days=60),
        )
        db.session.add(cancelled_trek)
        db.session.flush()
        cancelled = Booking(
            user_id=self.trekker.id,
            trek_id=cancelled_trek.id,
            status='Cancelled',
        )
        db.session.add_all([completed, cancelled])
        db.session.commit()

        response = self.client.get(
            '/api/bookings/mine',
            headers=self.auth_headers(self.trekker, 'trekker'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {booking['status'] for booking in response.json},
            {'Completed', 'Cancelled'},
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
        self.assertEqual(response.json['participants_count'], 1)
        self.assertEqual(response.json['participants'][0]['username'], 'walker')

        response = self.client.patch(
            f'/api/staff/treks/{self.trek.id}/status',
            headers=headers,
            json={'status': 'Started', 'available_slots': 0},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(db.session.get(Trek, self.trek.id).status, 'Started')
        self.assertEqual(db.session.get(Trek, self.trek.id).available_slots, 0)
        self.assertEqual(db.session.get(Booking, booking.id).status, 'Booked')
        self.assertEqual(
            self.client.post(
                f'/api/treks/{self.trek.id}/bookings',
                headers=self.auth_headers(self.other_trekker, 'trekker'),
            ).status_code,
            404,
        )

        response = self.client.patch(
            f'/api/staff/treks/{self.trek.id}/status',
            headers=headers,
            json={'status': 'Completed'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(db.session.get(Trek, self.trek.id).status, 'Completed')
        self.assertEqual(db.session.get(Booking, booking.id).status, 'Completed')
        dashboard_response = self.client.get('/api/staff/dashboard', headers=headers)
        self.assertEqual(dashboard_response.json['participants_count'], 1)

    def test_staff_cannot_set_invalid_available_slots_or_update_unassigned_treks(self):
        headers = self.auth_headers(self.staff_user, 'staff')
        for slots in (-1, 1.5, '2.5', True):
            response = self.client.patch(
                f'/api/staff/treks/{self.trek.id}/status',
                headers=headers,
                json={'available_slots': slots},
            )
            self.assertEqual(response.status_code, 400)
        self.assertEqual(db.session.get(Trek, self.trek.id).available_slots, 2)

        other_trek = Trek(
            name='Unassigned route',
            location='South Range',
            difficulty='Easy',
            duration=1,
            available_slots=4,
            status='Open',
            start_date=date.today() + timedelta(days=40),
            end_date=date.today() + timedelta(days=40),
        )
        db.session.add(other_trek)
        db.session.commit()
        response = self.client.patch(
            f'/api/staff/treks/{other_trek.id}/status',
            headers=headers,
            json={'available_slots': 1},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(db.session.get(Trek, other_trek.id).available_slots, 4)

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

    def test_admin_can_search_update_and_remove_treks(self):
        headers = self.auth_headers(self.admin, 'admin')
        response = self.client.get('/api/admin/treks?q=cedar', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([trek['name'] for trek in response.json], ['Cedar Ridge'])

        payload = {
            'name': 'Pine Ridge',
            'location': self.trek.location,
            'description': 'Updated description',
            'difficulty': 'Hard',
            'duration': 3,
            'available_slots': 5,
            'start_date': self.trek.start_date.isoformat(),
            'end_date': self.trek.end_date.isoformat(),
            'status': 'Closed',
        }
        response = self.client.patch(
            f'/api/admin/treks/{self.trek.id}',
            headers=headers,
            json=payload,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['name'], 'Pine Ridge')
        self.assertEqual(db.session.get(Trek, self.trek.id).status, 'Closed')

        response = self.client.delete(f'/api/admin/treks/{self.trek.id}', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(db.session.get(Trek, self.trek.id))
        self.assertIsNone(db.session.get(Staff, self.staff.id).assigned_trek)

    def test_admin_can_search_and_manage_users_and_staff(self):
        headers = self.auth_headers(self.admin, 'admin')
        response = self.client.get('/api/admin/users?q=Taylor', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json[0]['staff_name'], 'Taylor Guide')
        self.assertEqual(
            self.client.get('/api/admin/staff?q=Taylor', headers=headers).json[0]['name'],
            'Taylor Guide',
        )

        response = self.client.patch(
            f'/api/admin/staff/{self.staff.id}',
            headers=headers,
            json={'name': 'Morgan Guide', 'phone': '555-0199'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(db.session.get(Staff, self.staff.id).name, 'Morgan Guide')

        response = self.client.patch(
            f'/api/admin/users/{self.trekker.id}/status',
            headers=headers,
            json={'active': False},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(db.session.get(User, self.trekker.id).active)
        self.assertEqual(
            self.client.get(
                '/api/treks',
                headers=self.auth_headers(self.trekker, 'trekker'),
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post('/admin-login', json={
                'username': self.trekker.username,
                'password': 'walker-password',
                'role': 'trekker',
            }).status_code,
            401,
        )

        response = self.client.patch(
            f'/api/admin/users/{self.staff_user.id}/status',
            headers=headers,
            json={'blacklisted': True},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.client.get(
                '/api/staff/dashboard',
                headers=self.auth_headers(self.staff_user, 'staff'),
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.patch(
                f'/api/admin/users/{self.admin.id}/status',
                headers=headers,
                json={'active': False},
            ).status_code,
            403,
        )

    def test_admin_reports_include_booking_and_trek_statistics(self):
        headers = self.auth_headers(self.admin, 'admin')
        db.session.add(Booking(
            user_id=self.trekker.id,
            trek_id=self.trek.id,
            status='Booked',
        ))
        db.session.commit()

        response = self.client.get('/api/admin/reports', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['users'], 2)
        self.assertEqual(response.json['staff'], 1)
        self.assertEqual(response.json['total_treks'], 1)
        self.assertEqual(response.json['active_bookings'], 1)

    def test_admin_can_view_all_bookings_and_search_them(self):
        bookings = [
            Booking(user_id=self.trekker.id, trek_id=self.trek.id, status='Booked'),
            Booking(user_id=self.other_trekker.id, trek_id=self.trek.id, status='Cancelled'),
        ]
        db.session.add_all(bookings)
        db.session.commit()
        headers = self.auth_headers(self.admin, 'admin')

        response = self.client.get('/api/admin/bookings', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 2)
        self.assertEqual(response.json[0]['trek']['name'], 'Cedar Ridge')
        self.assertIn(response.json[0]['user']['username'], ('walker', 'another-walker'))

        response = self.client.get('/api/admin/bookings?q=another-walker', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 1)
        self.assertEqual(response.json[0]['user']['username'], 'another-walker')

        forbidden = self.client.get(
            '/api/admin/bookings',
            headers=self.auth_headers(self.trekker, 'trekker'),
        )
        self.assertEqual(forbidden.status_code, 403)

    def test_admin_cannot_remove_trek_with_booking_history(self):
        headers = self.auth_headers(self.admin, 'admin')
        db.session.add(Booking(
            user_id=self.trekker.id,
            trek_id=self.trek.id,
            status='Cancelled',
        ))
        db.session.commit()

        response = self.client.delete(f'/api/admin/treks/{self.trek.id}', headers=headers)
        self.assertEqual(response.status_code, 409)
        self.assertIsNotNone(db.session.get(Trek, self.trek.id))

    def test_admin_completing_trek_completes_active_bookings(self):
        booking = Booking(
            user_id=self.trekker.id,
            trek_id=self.trek.id,
            status='Booked',
        )
        db.session.add(booking)
        db.session.commit()
        response = self.client.patch(
            f'/api/admin/treks/{self.trek.id}',
            headers=self.auth_headers(self.admin, 'admin'),
            json={
                'name': self.trek.name,
                'location': self.trek.location,
                'description': self.trek.description,
                'difficulty': self.trek.difficulty,
                'duration': self.trek.duration,
                'available_slots': self.trek.available_slots,
                'start_date': self.trek.start_date.isoformat(),
                'end_date': self.trek.end_date.isoformat(),
                'status': 'Completed',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(db.session.get(Booking, booking.id).status, 'Completed')

    def test_role_mismatch_is_forbidden(self):
        response = self.client.get(
            '/api/admin/treks',
            headers=self.auth_headers(self.trekker, 'trekker'),
        )
        self.assertEqual(response.status_code, 403)


if __name__ == '__main__':
    unittest.main()
