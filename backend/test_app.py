import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_original_database_uri = os.environ.get('TMA_DATABASE_URI')
_original_redis_url = os.environ.pop('TMA_REDIS_URL', None)
_original_cache_type = os.environ.get('TMA_CACHE_TYPE')
os.environ['TMA_CACHE_TYPE'] = 'SimpleCache'
_test_database_directory = tempfile.TemporaryDirectory()
os.environ['TMA_DATABASE_URI'] = (
    f"sqlite:///{(Path(_test_database_directory.name) / 'test.db').as_posix()}"
)

from app import app, cache, initialize_database, migrate_booking_history
from flask_jwt_extended import create_access_token
from redis.exceptions import ConnectionError as RedisConnectionError
from models import Booking, Staff, Trek, User, db
from kombu.exceptions import OperationalError
from sqlalchemy import inspect, text
from werkzeug.security import generate_password_hash
from celery_app import celery_app
from tasks import build_monthly_activity_report, create_booking_export, local_today, send_daily_reminders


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
        cache.clear()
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
        if _original_redis_url is not None:
            os.environ['TMA_REDIS_URL'] = _original_redis_url
        if _original_cache_type is None:
            os.environ.pop('TMA_CACHE_TYPE', None)
        else:
            os.environ['TMA_CACHE_TYPE'] = _original_cache_type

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

    def test_public_staff_registration_requires_admin_provisioning(self):
        response = self.client.post('/register', json={
            'username': 'new-guide',
            'email': 'new-guide@example.test',
            'password': 'guide-password',
            'role': 'staff',
            'name': 'New Guide',
            'phone': '555-0199',
        })

        self.assertEqual(response.status_code, 403)
        self.assertIsNone(User.query.filter_by(username='new-guide').first())

    def test_trekker_can_browse_book_cancel_and_rebook_without_losing_history(self):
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
        history = Booking.query.filter_by(
            user_id=self.trekker.id,
            trek_id=self.trek.id,
        ).order_by(Booking.id.asc()).all()
        self.assertEqual([booking.status for booking in history], ['Cancelled', 'Booked'])
        self.assertEqual(db.session.get(Trek, self.trek.id).available_slots, 1)

    def test_booking_cannot_exceed_available_slots_or_book_closed_treks(self):
        headers = self.auth_headers(self.trekker, 'trekker')
        self.trek.available_slots = 0
        db.session.commit()

        response = self.client.post(
            f'/api/treks/{self.trek.id}/bookings',
            headers=headers,
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Booking.query.count(), 0)
        self.assertEqual(db.session.get(Trek, self.trek.id).available_slots, 0)

        self.trek.available_slots = 2
        self.trek.status = 'Closed'
        db.session.commit()
        response = self.client.post(
            f'/api/treks/{self.trek.id}/bookings',
            headers=headers,
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(Booking.query.count(), 0)
        self.assertEqual(db.session.get(Trek, self.trek.id).available_slots, 2)

        self.trek.status = 'Open'
        self.trek.available_slots = 1
        db.session.commit()
        self.assertEqual(
            self.client.post(
                f'/api/treks/{self.trek.id}/bookings',
                headers=headers,
            ).status_code,
            201,
        )
        response = self.client.post(
            f'/api/treks/{self.trek.id}/bookings',
            headers=self.auth_headers(self.other_trekker, 'trekker'),
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Booking.query.filter_by(trek_id=self.trek.id).count(), 1)
        self.assertEqual(db.session.get(Trek, self.trek.id).available_slots, 0)

    def test_available_treks_support_search_and_filters(self):
        easy_trek = Trek(
            name='Willow Path',
            location='East Range',
            difficulty='Easy',
            duration=1,
            available_slots=3,
            status='Open',
            start_date=date.today() + timedelta(days=40),
            end_date=date.today() + timedelta(days=40),
        )
        hard_trek = Trek(
            name='Granite Peak',
            location='East Range',
            difficulty='Hard',
            duration=4,
            available_slots=3,
            status='Open',
            start_date=date.today() + timedelta(days=50),
            end_date=date.today() + timedelta(days=53),
        )
        db.session.add_all([easy_trek, hard_trek])
        db.session.commit()
        headers = self.auth_headers(self.trekker, 'trekker')

        response = self.client.get(
            '/api/treks?q=east&difficulty=Hard&location=Range&min_duration=3&max_duration=5',
            headers=headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual([trek['name'] for trek in response.json], ['Granite Peak'])

        invalid = self.client.get('/api/treks?min_duration=not-a-number', headers=headers)
        self.assertEqual(invalid.status_code, 400)
        invalid = self.client.get('/api/treks?min_duration=4&max_duration=2', headers=headers)
        self.assertEqual(invalid.status_code, 400)

    def test_available_treks_only_returns_bookable_treks(self):
        full_trek = Trek(
            name='Full Trek',
            location='North Range',
            difficulty='Easy',
            duration=1,
            available_slots=0,
            status='Open',
            start_date=date.today() + timedelta(days=40),
            end_date=date.today() + timedelta(days=40),
        )
        closed_trek = Trek(
            name='Closed Trek',
            location='North Range',
            difficulty='Easy',
            duration=1,
            available_slots=3,
            status='Closed',
            start_date=date.today() + timedelta(days=40),
            end_date=date.today() + timedelta(days=40),
        )
        past_trek = Trek(
            name='Past Trek',
            location='North Range',
            difficulty='Easy',
            duration=1,
            available_slots=3,
            status='Open',
            start_date=date.today() - timedelta(days=2),
            end_date=date.today() - timedelta(days=2),
        )
        db.session.add_all([full_trek, closed_trek, past_trek])
        db.session.commit()
        headers = self.auth_headers(self.trekker, 'trekker')
        response = self.client.get('/api/treks', headers=headers)

        self.assertEqual(response.status_code, 200)
        self.assertEqual([trek['name'] for trek in response.json], [self.trek.name])

    def test_available_treks_are_cached_with_configured_expiration(self):
        headers = self.auth_headers(self.trekker, 'trekker')
        with patch('app.cache.set', wraps=cache.set) as cache_set:
            response = self.client.get('/api/treks', headers=headers)

        self.assertEqual(response.status_code, 200)
        cache_set.assert_called_once()
        self.assertEqual(
            cache_set.call_args.kwargs['timeout'],
            app.config['TREK_CACHE_SECONDS'],
        )

    def test_available_treks_fall_back_to_database_when_cache_is_unavailable(self):
        headers = self.auth_headers(self.trekker, 'trekker')
        with (
            patch('app.cache.get', side_effect=RedisConnectionError('cache unavailable')),
            patch('app.cache.set', side_effect=RedisConnectionError('cache unavailable')),
        ):
            response = self.client.get('/api/treks', headers=headers)

        self.assertEqual(response.status_code, 200)
        self.assertEqual([trek['name'] for trek in response.json], [self.trek.name])

    def test_creating_trek_invalidates_available_trek_cache(self):
        trekker_headers = self.auth_headers(self.trekker, 'trekker')
        admin_headers = self.auth_headers(self.admin, 'admin')
        initial_response = self.client.get('/api/treks', headers=trekker_headers)
        self.assertEqual([trek['name'] for trek in initial_response.json], [self.trek.name])

        payload = {
            'name': 'Newly Available Trek',
            'location': 'South Range',
            'difficulty': 'Easy',
            'duration': 1,
            'available_slots': 3,
            'start_date': (date.today() + timedelta(days=60)).isoformat(),
            'end_date': (date.today() + timedelta(days=60)).isoformat(),
            'status': 'Open',
        }
        create_response = self.client.post(
            '/api/admin/treks',
            headers=admin_headers,
            json=payload,
        )
        self.assertEqual(create_response.status_code, 201)

        updated_response = self.client.get('/api/treks', headers=trekker_headers)
        self.assertEqual(
            {trek['name'] for trek in updated_response.json},
            {self.trek.name, payload['name']},
        )

    def test_booking_history_migration_allows_retry_without_erasing_old_records(self):
        old_booking = Booking(
            user_id=self.trekker.id,
            trek_id=self.trek.id,
            status='Cancelled',
        )
        db.session.add(old_booking)
        db.session.commit()
        db.session.execute(text(
            'CREATE UNIQUE INDEX uq_booking_user_trek ON bookings (user_id, trek_id)'
        ))
        db.session.commit()

        migrate_booking_history()

        second_booking = Booking(
            user_id=self.trekker.id,
            trek_id=self.trek.id,
            status='Cancelled',
        )
        db.session.add(second_booking)
        db.session.commit()
        self.assertEqual(
            Booking.query.filter_by(user_id=self.trekker.id, trek_id=self.trek.id).count(),
            2,
        )
        self.assertTrue(any(
            index['name'] == 'uq_booking_active_user_trek'
            for index in inspect(db.engine).get_indexes('bookings')
        ))

    def test_available_trek_cache_is_invalidated_after_booking(self):
        headers = self.auth_headers(self.trekker, 'trekker')
        first_response = self.client.get('/api/treks', headers=headers)
        self.assertEqual(first_response.json[0]['available_slots'], 2)

        self.assertEqual(
            self.client.post(f'/api/treks/{self.trek.id}/bookings', headers=headers).status_code,
            201,
        )
        refreshed_response = self.client.get('/api/treks', headers=headers)
        self.assertEqual(refreshed_response.json[0]['available_slots'], 1)

    def test_daily_reminder_emails_users_with_tomorrow_bookings(self):
        tomorrow = local_today() + timedelta(days=1)
        tomorrow_trek = Trek(
            name='Tomorrow Trail',
            location='East Range',
            description='Bring water and a rain jacket.',
            difficulty='Easy',
            duration=1,
            available_slots=3,
            status='Open',
            start_date=tomorrow,
            end_date=tomorrow,
        )
        db.session.add(tomorrow_trek)
        db.session.flush()
        db.session.add(Booking(
            user_id=self.trekker.id,
            trek_id=tomorrow_trek.id,
            status='Booked',
        ))
        db.session.commit()

        with patch('tasks.send_email') as send_email_mock:
            result = send_daily_reminders.run()

        self.assertEqual(result['recipients'], 1)
        send_email_mock.assert_called_once()
        self.assertEqual(send_email_mock.call_args.args[0], self.trekker.email)
        self.assertIn('Bring water and a rain jacket.', send_email_mock.call_args.args[2])

    def test_monthly_report_counts_completed_treks_and_participants(self):
        period_start = date(2025, 12, 1)
        period_end = date(2026, 1, 1)
        completed_trek = Trek(
            name='Winter Ridge',
            location='North Range',
            description='',
            difficulty='Hard',
            duration=2,
            available_slots=5,
            status='Completed',
            start_date=date(2025, 12, 10),
            end_date=date(2025, 12, 11),
        )
        db.session.add(completed_trek)
        db.session.flush()
        db.session.add_all([
            Booking(user_id=self.trekker.id, trek_id=completed_trek.id, status='Completed'),
            Booking(user_id=self.other_trekker.id, trek_id=completed_trek.id, status='Completed'),
        ])
        db.session.commit()

        report = build_monthly_activity_report(period_end)
        self.assertEqual(report['period_start'], period_start)
        self.assertEqual(report['period_end'], period_end)
        self.assertEqual(report['treks_conducted'], 1)
        self.assertEqual(report['users_participated'], 2)
        self.assertEqual(report['popular_treks'][0]['name'], 'Winter Ridge')
        self.assertIn('<html>', report['html_body'])

    def test_booking_export_contains_all_booking_history_columns(self):
        db.session.add(Booking(
            user_id=self.trekker.id,
            trek_id=self.trek.id,
            status='Cancelled',
        ))
        db.session.commit()
        original_export_dir = app.config['EXPORT_DIR']
        with tempfile.TemporaryDirectory() as export_dir:
            app.config['EXPORT_DIR'] = export_dir
            try:
                export = create_booking_export(self.trekker.id, 'unit-test-export')
                content = Path(export['path']).read_text(encoding='utf-8-sig')
            finally:
                app.config['EXPORT_DIR'] = original_export_dir

        self.assertEqual(export['row_count'], 1)
        self.assertIn('User ID,Trek Name,Location,Booking Status,Dates', content)
        self.assertIn('2,Cedar Ridge', content)
        self.assertIn('Cancelled', content)

    def test_celery_has_daily_and_monthly_schedules(self):
        schedules = celery_app.conf.beat_schedule
        self.assertIn('daily-upcoming-trek-reminders', schedules)
        self.assertIn('monthly-trekking-activity-report', schedules)
        self.assertEqual(
            schedules['daily-upcoming-trek-reminders']['task'],
            'tasks.send_daily_reminders',
        )
        self.assertEqual(
            schedules['monthly-trekking-activity-report']['schedule'].day_of_month,
            {1},
        )

    def test_booking_export_job_is_async_and_owned_by_requesting_user(self):
        headers = self.auth_headers(self.trekker, 'trekker')
        with patch('tasks.export_booking_history.apply_async') as enqueue:
            enqueue.return_value.id = 'export-job-id'
            response = self.client.post('/api/bookings/export', headers=headers)

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json['task_id'], 'export-job-id')
        enqueue.assert_called_once_with(args=(self.trekker.id,), retry=False)
        self.assertEqual(cache.get('booking-export-owner:export-job-id'), self.trekker.id)

        with patch('celery_app.celery_app.AsyncResult') as async_result:
            async_result.return_value = SimpleNamespace(state='PENDING', result=None)
            status_response = self.client.get(
                '/api/bookings/export/export-job-id',
                headers=headers,
            )
            self.assertEqual(status_response.status_code, 200)
            self.assertEqual(status_response.json['status'], 'PENDING')

            other_response = self.client.get(
                '/api/bookings/export/export-job-id',
                headers=self.auth_headers(self.other_trekker, 'trekker'),
            )
            self.assertEqual(other_response.status_code, 404)
            async_result.assert_called_once()

    def test_booking_export_is_downloadable_only_after_success(self):
        headers = self.auth_headers(self.trekker, 'trekker')
        with tempfile.TemporaryDirectory() as export_dir:
            export_path = Path(export_dir) / 'ready.csv'
            export_path.write_text('User ID,Trek Name\n2,Cedar Ridge\n', encoding='utf-8')
            cache.set('booking-export-owner:ready-job', self.trekker.id, timeout=3600)
            completed_task = SimpleNamespace(
                state='SUCCESS',
                result={'user_id': self.trekker.id, 'path': str(export_path), 'row_count': 1},
            )
            with patch('celery_app.celery_app.AsyncResult', return_value=completed_task):
                response = self.client.get(
                    '/api/bookings/export/ready-job',
                    headers=headers,
                )
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.json['ready'])
                self.assertEqual(response.json['row_count'], 1)

                download_response = self.client.get(
                    '/api/bookings/export/ready-job/download',
                    headers=headers,
                )
                self.assertEqual(download_response.status_code, 200)
                self.assertIn(b'Cedar Ridge', download_response.data)
                download_response.close()

    def test_booking_export_downloads_synchronously_when_queue_is_unavailable(self):
        headers = self.auth_headers(self.trekker, 'trekker')
        db.session.add(Booking(user_id=self.trekker.id, trek_id=self.trek.id))
        db.session.commit()
        original_export_dir = app.config['EXPORT_DIR']
        with tempfile.TemporaryDirectory() as export_dir:
            app.config['EXPORT_DIR'] = export_dir
            try:
                with patch(
                    'tasks.export_booking_history.apply_async',
                    side_effect=OperationalError('broker unavailable'),
                ):
                    response = self.client.post('/api/bookings/export', headers=headers)
                try:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.mimetype, 'text/csv')
                    self.assertIn(b'User ID,Trek Name,Location,Booking Status,Dates', response.data)
                    self.assertIn(b'Cedar Ridge', response.data)
                finally:
                    response.close()
            finally:
                app.config['EXPORT_DIR'] = original_export_dir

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

    def test_staff_account_can_only_be_created_by_admin(self):
        response = self.client.post('/register', json={
            'username': 'self-created-guide',
            'email': 'self-guide@example.test',
            'password': 'guide-password',
            'role': 'staff',
        })
        self.assertEqual(response.status_code, 403)
        self.assertIsNone(User.query.filter_by(username='self-created-guide').first())

        response = self.client.post('/api/admin/staff', json={
            'name': 'Admin Created Guide',
            'phone': '555-0144',
            'username': 'admin-created-guide',
            'email': 'admin-guide@example.test',
            'password': 'guide-password',
        }, headers=self.auth_headers(self.admin, 'admin'))
        self.assertEqual(response.status_code, 201)

        login = self.client.post('/admin-login', json={
            'username': 'admin-created-guide',
            'password': 'guide-password',
            'role': 'staff',
        })
        self.assertEqual(login.status_code, 200)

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

    def test_admin_cannot_create_or_update_duplicate_treks(self):
        headers = self.auth_headers(self.admin, 'admin')
        duplicate_payload = {
            'name': self.trek.name.lower(),
            'location': self.trek.location.lower(),
            'description': 'Different description.',
            'difficulty': 'Hard',
            'duration': 3,
            'available_slots': 5,
            'start_date': self.trek.start_date.isoformat(),
            'end_date': self.trek.end_date.isoformat(),
            'status': 'Open',
        }

        duplicate_response = self.client.post(
            '/api/admin/treks',
            headers=headers,
            json=duplicate_payload,
        )
        self.assertEqual(duplicate_response.status_code, 409)
        self.assertEqual(Trek.query.count(), 1)

        different_dates_payload = {
            **duplicate_payload,
            'name': self.trek.name,
            'location': self.trek.location,
            'start_date': (self.trek.start_date + timedelta(days=1)).isoformat(),
            'end_date': (self.trek.end_date + timedelta(days=1)).isoformat(),
        }
        different_dates_response = self.client.post(
            '/api/admin/treks',
            headers=headers,
            json=different_dates_payload,
        )
        self.assertEqual(different_dates_response.status_code, 201)

        update_response = self.client.patch(
            f"/api/admin/treks/{different_dates_response.json['id']}",
            headers=headers,
            json=duplicate_payload,
        )
        self.assertEqual(update_response.status_code, 409)
        self.assertEqual(
            db.session.get(Trek, different_dates_response.json['id']).start_date,
            self.trek.start_date + timedelta(days=1),
        )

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
            Booking(user_id=self.trekker.id, trek_id=self.trek.id, status='Completed'),
        ]
        db.session.add_all(bookings)
        db.session.commit()
        headers = self.auth_headers(self.admin, 'admin')

        response = self.client.get('/api/admin/bookings', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 3)
        self.assertEqual(
            {booking['status'] for booking in response.json},
            {'Booked', 'Cancelled', 'Completed'},
        )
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
