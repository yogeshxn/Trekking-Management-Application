from datetime import date, datetime, timezone
from functools import wraps
import os
from pathlib import Path
from uuid import uuid4

from flask import Flask, jsonify, request, send_file
from flask_caching import Cache
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from kombu.exceptions import OperationalError
from redis.exceptions import RedisError
from sqlalchemy import MetaData, func, inspect, insert, or_, select, text, update
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from models import Booking, Staff, Trek, User, db

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('TMA_DATABASE_URI', 'sqlite:///tma.db')
app.config['SECRET_KEY'] = '1234'
app.config['JWT_SECRET_KEY'] = 'super-secret-key'
app.config['INITIAL_ADMIN_USERNAME'] = os.environ.get('TMA_ADMIN_USERNAME', 'admin')
app.config['INITIAL_ADMIN_EMAIL'] = os.environ.get('TMA_ADMIN_EMAIL', 'admin@gmail.com')
app.config['INITIAL_ADMIN_PASSWORD'] = os.environ.get('TMA_ADMIN_PASSWORD', 'admin123')
redis_url = os.environ.get('TMA_REDIS_URL', 'redis://localhost:6379/0')
app.config['CACHE_TYPE'] = os.environ.get('TMA_CACHE_TYPE', 'RedisCache')
app.config['CACHE_REDIS_URL'] = redis_url
app.config['TREK_CACHE_SECONDS'] = int(os.environ.get('TMA_TREK_CACHE_SECONDS', '60'))
if app.config['TREK_CACHE_SECONDS'] < 1:
    raise ValueError('TMA_TREK_CACHE_SECONDS must be a positive integer.')
app.config['EXPORT_DIR'] = os.environ.get(
    'TMA_EXPORT_DIR',
    str(Path(__file__).parent / 'instance' / 'exports'),
)

CORS(app)
JWTManager(app)
db.init_app(app)
cache = Cache(app)


def invalidate_available_treks():
    try:
        cache.delete('available_treks')
    except RedisError:
        app.logger.warning(
            'Could not invalidate the available treks cache; cached results may remain until expiration.',
            exc_info=True,
        )


def migrate_booking_history():
    inspector = inspect(db.engine)
    dialect = db.engine.dialect.name
    unique_constraints = inspector.get_unique_constraints('bookings')
    unique_indexes = inspector.get_indexes('bookings')
    legacy_constraints = [
        constraint for constraint in unique_constraints
        if set(constraint.get('column_names') or ()) == {'user_id', 'trek_id'}
    ]
    legacy_indexes = [
        index for index in unique_indexes
        if (
            index.get('name') == 'uq_booking_user_trek'
            and not index.get('duplicates_constraint')
        )
        or (
            index.get('unique')
            and set(index.get('column_names') or ()) == {'user_id', 'trek_id'}
            and index.get('name') != 'uq_booking_active_user_trek'
            and not index.get('duplicates_constraint')
        )
    ]

    if dialect == 'sqlite' and (legacy_constraints or legacy_indexes):
        source_table = db.metadata.tables['bookings']
        columns = [column.name for column in source_table.columns]
        with db.engine.begin() as connection:
            connection.exec_driver_sql(
                'DROP INDEX IF EXISTS uq_booking_active_user_trek'
            )
            migration_metadata = MetaData()
            migration_metadata.reflect(bind=connection, only=('users', 'treks'))
            replacement_table = source_table.to_metadata(
                migration_metadata,
                name='bookings_history_migration',
            )
            replacement_table.create(connection)
            connection.execute(insert(replacement_table).from_select(
                columns,
                select(*(source_table.c[column] for column in columns)),
            ))
            connection.exec_driver_sql('DROP TABLE bookings')
            connection.exec_driver_sql(
                'ALTER TABLE bookings_history_migration RENAME TO bookings'
            )
    elif dialect != 'sqlite' and (legacy_constraints or legacy_indexes):
        preparer = db.engine.dialect.identifier_preparer
        with db.engine.begin() as connection:
            for constraint in legacy_constraints:
                name = constraint['name']
                if name is None:
                    continue
                constraint_name = preparer.quote(name)
                connection.exec_driver_sql(
                    f'ALTER TABLE bookings DROP CONSTRAINT {constraint_name}'
                )
            for index in legacy_indexes:
                if index['name'] is None:
                    continue
                index_name = preparer.quote(index['name'])
                connection.exec_driver_sql(f'DROP INDEX {index_name}')

    for index in db.metadata.tables['bookings'].indexes:
        index.create(db.engine, checkfirst=True)


def verify_password(user, password):
    if user.password.startswith(('scrypt:', 'pbkdf2:')):
        return check_password_hash(user.password, password)

    if user.password == password:
        user.password = generate_password_hash(password)
        db.session.commit()
        return True

    return False


def role_required(role):
    def decorate(handler):
        @wraps(handler)
        @jwt_required()
        def wrapped(*args, **kwargs):
            if get_jwt().get('role') != role:
                return jsonify({'error': 'You do not have permission to perform this action.'}), 403
            user = db.session.get(User, int(get_jwt_identity()))
            if not user or not user.active or user.blacklisted or user.role != role:
                return jsonify({'error': 'This account is inactive or unavailable.'}), 403
            return handler(*args, **kwargs)

        return wrapped

    return decorate


def parse_trek_payload(data):
    required_fields = ('name', 'location', 'difficulty', 'duration', 'available_slots', 'start_date', 'end_date')
    if not isinstance(data, dict) or any(not data.get(field) for field in required_fields):
        return None, 'Complete all required trek details.'
    if not isinstance(data['name'], str) or not isinstance(data['location'], str):
        return None, 'Trek name and location must be text.'
    if not isinstance(data.get('description', ''), str):
        return None, 'Trek description must be text.'

    try:
        duration = int(data['duration'])
        available_slots = int(data['available_slots'])
        start_date = date.fromisoformat(data['start_date'])
        end_date = date.fromisoformat(data['end_date'])
    except (TypeError, ValueError):
        return None, 'Use valid dates, duration, and available slot values.'

    if duration < 1 or available_slots < 1:
        return None, 'Duration and available slots must be greater than zero.'
    if not data['name'].strip() or not data['location'].strip():
        return None, 'Trek name and location are required.'
    if data['difficulty'] not in ('Easy', 'Moderate', 'Hard'):
        return None, 'Choose Easy, Moderate, or Hard difficulty.'
    if end_date < start_date:
        return None, 'The end date cannot be before the start date.'

    status = data.get('status', 'Open')
    if status not in ('Open', 'Closed', 'Started', 'Completed'):
        return None, 'Choose a valid trek status.'

    return {
        'name': data['name'].strip(),
        'location': data['location'].strip(),
        'description': str(data.get('description', '')).strip(),
        'difficulty': data['difficulty'],
        'duration': duration,
        'available_slots': available_slots,
        'start_date': start_date,
        'end_date': end_date,
        'status': status,
    }, None


def find_duplicate_trek(data, exclude_trek_id=None):
    query = Trek.query.filter(
        func.lower(Trek.name) == data['name'].lower(),
        func.lower(Trek.location) == data['location'].lower(),
        Trek.start_date == data['start_date'],
        Trek.end_date == data['end_date'],
    )
    if exclude_trek_id is not None:
        query = query.filter(Trek.id != exclude_trek_id)
    return query.first()


def trek_summary(trek):
    staff = db.session.get(Staff, trek.assigned_staff_id) if trek.assigned_staff_id else None
    return {
        'id': trek.id,
        'name': trek.name,
        'location': trek.location,
        'description': trek.description,
        'difficulty': trek.difficulty,
        'duration': trek.duration,
        'available_slots': trek.available_slots,
        'status': trek.status,
        'start_date': trek.start_date.isoformat(),
        'end_date': trek.end_date.isoformat(),
        'assigned_staff_id': trek.assigned_staff_id,
        'assigned_staff_name': staff.name if staff else None,
    }


def initialize_database():
    db.create_all()
    inspector = inspect(db.engine)

    trek_columns = {column['name'] for column in inspector.get_columns('treks')}
    if 'description' not in trek_columns:
        db.session.execute(text("ALTER TABLE treks ADD COLUMN description TEXT NOT NULL DEFAULT ''"))

    staff_columns = {column['name'] for column in inspector.get_columns('staffs')}
    if 'user_id' not in staff_columns:
        db.session.execute(text('ALTER TABLE staffs ADD COLUMN user_id INTEGER REFERENCES users(id)'))
    user_columns = {column['name'] for column in inspector.get_columns('users')}
    if 'active' not in user_columns:
        db.session.execute(text('ALTER TABLE users ADD COLUMN active BOOLEAN NOT NULL DEFAULT 1'))
    if 'blacklisted' not in user_columns:
        db.session.execute(text('ALTER TABLE users ADD COLUMN blacklisted BOOLEAN NOT NULL DEFAULT 0'))
    db.session.execute(
        text('CREATE UNIQUE INDEX IF NOT EXISTS ix_staffs_user_id ON staffs (user_id)')
    )
    db.session.commit()
    migrate_booking_history()
    ensure_initial_admin()


def ensure_initial_admin():
    admins = User.query.filter_by(role='admin').all()
    if len(admins) > 1:
        raise RuntimeError(
            'Multiple administrator accounts exist. Resolve them before starting the application.'
        )
    if admins:
        return

    username = app.config['INITIAL_ADMIN_USERNAME'].strip()
    email = app.config['INITIAL_ADMIN_EMAIL'].strip().lower()
    password = app.config['INITIAL_ADMIN_PASSWORD']
    if not username or not email or not isinstance(password, str) or len(password) < 8:
        raise RuntimeError(
            'Configure an initial administrator username, email, and password of at least 8 characters.'
        )
    if User.query.filter(or_(User.username == username, User.email == email)).first():
        raise RuntimeError(
            'The configured initial administrator username or email is already in use.'
        )

    admin = User()
    admin.username = username
    admin.email = email
    admin.password = generate_password_hash(password)
    admin.role = 'admin'
    db.session.add(admin)
    db.session.commit()


@app.route('/register', methods=['POST'])
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Invalid input.'}), 400

    username = data.get('username')
    email = data.get('email')
    password = data.get('password', '')
    if not isinstance(username, str) or not isinstance(email, str) or not isinstance(password, str):
        return jsonify({'error': 'Enter a username, valid email, and password with at least 8 characters.'}), 400
    username = username.strip()
    email = email.strip().lower()
    if not username or '@' not in email or len(password) < 8:
        return jsonify({'error': 'Enter a username, valid email, and password with at least 8 characters.'}), 400
    if data.get('role') == 'staff':
        return jsonify({'error': 'Trek staff accounts can only be created by an administrator.'}), 403

    user = User()
    user.username = username
    user.email = email
    user.password = generate_password_hash(password)
    user.role = 'trekker'
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'That username or email is already registered.'}), 409

    return jsonify({'message': 'Registration successful.', 'role': 'trekker'}), 201


@app.route('/admin-login', methods=['POST'])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Invalid input.'}), 400

    username = data.get('username')
    password = data.get('password', '')
    role = data.get('role')
    if not isinstance(username, str):
        return jsonify({'error': 'Invalid username or password.'}), 400
    username = username.strip()
    if role not in ('trekker', 'staff', 'admin'):
        return jsonify({'error': 'Invalid account role.'}), 400

    user = User.query.filter_by(username=username, role=role).first()
    if (
        not user
        or not user.active
        or user.blacklisted
        or not isinstance(password, str)
        or not verify_password(user, password)
    ):
        return jsonify({'error': 'Invalid username, password, or role.'}), 401

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={'role': user.role},
    )
    return jsonify({
        'message': 'Login successful.',
        'role': user.role,
        'access_token': access_token,
    }), 200


@app.get('/api/treks')
@role_required('trekker')
def list_available_treks():
    try:
        treks = cache.get('available_treks')
    except RedisError:
        app.logger.warning(
            'Could not read the available treks cache; loading treks from the database.',
            exc_info=True,
        )
        treks = None

    if treks is None:
        rows = Trek.query.filter(
            Trek.status == 'Open',
            Trek.start_date >= date.today(),
            Trek.available_slots > 0,
        ).order_by(Trek.start_date.asc()).all()
        treks = [trek_summary(trek) for trek in rows]
        try:
            cache.set(
                'available_treks',
                treks,
                timeout=app.config['TREK_CACHE_SECONDS'],
            )
        except RedisError:
            app.logger.warning(
                'Could not cache the available treks; returning the database results.',
                exc_info=True,
            )

    query = request.args.get('q', '').strip().casefold()
    difficulty = request.args.get('difficulty', '').strip().casefold()
    location = request.args.get('location', '').strip().casefold()

    def parse_duration(name):
        value = request.args.get(name)
        if value is None or value == '':
            return None
        try:
            parsed = int(value)
        except ValueError:
            return None
        return parsed if parsed > 0 else None

    min_duration = parse_duration('min_duration')
    max_duration = parse_duration('max_duration')
    for name in ('min_duration', 'max_duration'):
        value = request.args.get(name)
        if value not in (None, '') and parse_duration(name) is None:
            return jsonify({'error': f'{name} must be a whole number greater than zero.'}), 400
    if min_duration and max_duration and min_duration > max_duration:
        return jsonify({'error': 'Minimum duration cannot exceed maximum duration.'}), 400

    if difficulty and difficulty not in ('easy', 'moderate', 'hard'):
        return jsonify({'error': 'Choose Easy, Moderate, or Hard difficulty.'}), 400

    treks = [
        trek for trek in treks
        if (
            (not query or query in f"{trek['name']} {trek['location']}".casefold())
            and (not difficulty or trek['difficulty'].casefold() == difficulty)
            and (not location or location in trek['location'].casefold())
            and (min_duration is None or trek['duration'] >= min_duration)
            and (max_duration is None or trek['duration'] <= max_duration)
        )
    ]
    return jsonify(treks)


@app.get('/api/profile')
@role_required('trekker')
def get_my_profile():
    user = db.session.get(User, int(get_jwt_identity()))
    if user is None:
        return jsonify({'error': 'User not found.'}), 404
    return jsonify({
        'username': user.username,
        'email': user.email,
    })


@app.patch('/api/profile')
@role_required('trekker')
def update_my_profile():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return jsonify({'error': 'Provide profile details to update.'}), 400
    if set(data) - {'username', 'email', 'password'}:
        return jsonify({'error': 'Only username, email, and password can be updated.'}), 400

    user = db.session.get(User, int(get_jwt_identity()))
    if user is None:
        return jsonify({'error': 'User not found.'}), 404
    username = data.get('username', user.username)
    email = data.get('email', user.email)
    password = data.get('password')

    if (
        not isinstance(username, str)
        or not isinstance(email, str)
        or not username.strip()
        or len(username.strip()) > 80
        or not email.strip()
        or len(email.strip()) > 120
        or '@' not in email.strip()
    ):
        return jsonify({'error': 'Enter a username and valid email address.'}), 400
    if 'password' in data and (
        not isinstance(password, str)
        or len(password) < 8
    ):
        return jsonify({'error': 'A new password must have at least 8 characters.'}), 400

    user.username = username.strip()
    user.email = email.strip().lower()
    if 'password' in data:
        assert isinstance(password, str)
        user.password = generate_password_hash(password)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'That username or email is already in use.'}), 409

    return jsonify({
        'message': 'Profile updated.',
        'username': user.username,
        'email': user.email,
    })


@app.get('/api/bookings/mine')
@role_required('trekker')
def list_my_bookings():
    user_id = int(get_jwt_identity())
    bookings = Booking.query.filter_by(user_id=user_id).order_by(Booking.booking_date.desc()).all()
    result = []
    for booking in bookings:
        trek = db.session.get(Trek, booking.trek_id)
        if trek:
            result.append({
                'id': booking.id,
                'status': booking.status,
                'payment_status': booking.payment_status,
                'booking_date': booking.booking_date.isoformat() if booking.booking_date else None,
                'trek': trek_summary(trek),
            })
    return jsonify(result)


@app.post('/api/treks/<int:trek_id>/bookings')
@role_required('trekker')
def book_trek(trek_id):
    user_id = int(get_jwt_identity())
    trek = db.session.get(Trek, trek_id)
    if not trek or trek.status != 'Open' or trek.start_date < date.today():
        return jsonify({'error': 'This trek is not currently available to book.'}), 404

    bookings = Booking.query.filter_by(user_id=user_id, trek_id=trek_id).all()
    if any(booking.status == 'Booked' for booking in bookings):
        return jsonify({'error': 'You already have a booking for this trek.'}), 409
    if any(booking.status == 'Completed' for booking in bookings):
        return jsonify({'error': 'You have already completed this trek.'}), 409

    update_result = db.session.execute(
        update(Trek)
        .where(
            Trek.id == trek_id,
            Trek.status == 'Open',
            Trek.start_date >= date.today(),
            Trek.available_slots > 0,
        )
        .values(available_slots=Trek.available_slots - 1)
    )
    if getattr(update_result, 'rowcount', 0) != 1:
        db.session.rollback()
        return jsonify({'error': 'This trek is fully booked.'}), 409

    booking = Booking()
    booking.user_id = user_id
    booking.trek_id = trek_id
    booking.status = 'Booked'
    booking.payment_status = 'Pending'
    booking.booking_date = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.add(booking)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'Could not create the booking. Please check for an existing booking.'}), 409
    invalidate_available_treks()
    return jsonify({'message': 'Your place is booked.', 'booking_id': booking.id}), 201


@app.delete('/api/bookings/<int:booking_id>')
@role_required('trekker')
def cancel_booking(booking_id):
    user_id = int(get_jwt_identity())
    booking = Booking.query.filter_by(id=booking_id, user_id=user_id).first()
    if not booking:
        return jsonify({'error': 'Booking not found.'}), 404
    if booking.status != 'Booked':
        return jsonify({'error': 'Only active bookings can be cancelled.'}), 409

    cancellation = db.session.execute(
        update(Booking)
        .where(
            Booking.id == booking_id,
            Booking.user_id == user_id,
            Booking.status == 'Booked',
        )
        .values(status='Cancelled')
        .returning(Booking.id)
    )
    if cancellation.scalar_one_or_none() is None:
        db.session.rollback()
        return jsonify({'error': 'This booking has already been cancelled.'}), 409

    trek = db.session.get(Trek, booking.trek_id)
    if trek:
        trek.available_slots += 1
    db.session.commit()
    invalidate_available_treks()
    return jsonify({'message': 'Your booking has been cancelled.'})


@app.post('/api/bookings/export')
@role_required('trekker')
def request_booking_export():
    from tasks import create_booking_export, export_booking_history

    user_id = int(get_jwt_identity())
    try:
        task = export_booking_history.apply_async(args=(user_id,), retry=False)
        cache.set(f'booking-export-owner:{task.id}', user_id, timeout=3600)
    except (OperationalError, RedisError):
        app.logger.warning(
            'Could not queue the booking export; generating it synchronously.',
            exc_info=True,
        )
        export = create_booking_export(user_id, uuid4().hex)
        return send_file(
            export['path'],
            mimetype='text/csv',
            as_attachment=True,
            download_name='trekking-history.csv',
        )

    return jsonify({'task_id': task.id, 'status': 'PENDING'}), 202


def get_owned_export(task_id):
    user_id = int(get_jwt_identity())
    owner_id = cache.get(f'booking-export-owner:{task_id}')
    if owner_id is None or owner_id != user_id:
        return None, (jsonify({'error': 'Export job not found.'}), 404)

    from celery_app import celery_app

    task = celery_app.AsyncResult(task_id)
    if task.state == 'SUCCESS' and task.result['user_id'] != user_id:
        return None, (jsonify({'error': 'Export job not found.'}), 404)
    return task, None


@app.get('/api/bookings/export/<task_id>')
@role_required('trekker')
def get_booking_export_status(task_id):
    task, error_response = get_owned_export(task_id)
    if error_response is not None:
        return error_response
    if task is None:
        return jsonify({'error': 'Export job not found.'}), 404
    response = {'task_id': task_id, 'status': task.state}
    if task.state == 'SUCCESS':
        response.update({
            'ready': True,
            'row_count': task.result['row_count'],
            'download_url': f'/api/bookings/export/{task_id}/download',
        })
    elif task.state == 'FAILURE':
        response['error'] = 'The export could not be generated. Please try again.'
    return jsonify(response)


@app.get('/api/bookings/export/<task_id>/download')
@role_required('trekker')
def download_booking_export(task_id):
    task, error_response = get_owned_export(task_id)
    if error_response is not None:
        return error_response
    if task is None:
        return jsonify({'error': 'Export job not found.'}), 404
    if task.state != 'SUCCESS':
        return jsonify({'error': 'The export is not ready yet.'}), 409

    export_path = Path(task.result['path'])
    if not export_path.is_file():
        return jsonify({'error': 'The export file is no longer available. Please request a new export.'}), 410
    return send_file(
        export_path,
        mimetype='text/csv',
        as_attachment=True,
        download_name='trekking-history.csv',
    )


@app.get('/api/staff/dashboard')
@role_required('staff')
def staff_dashboard():
    user_id = int(get_jwt_identity())
    staff = Staff.query.filter_by(user_id=user_id).first()
    if not staff:
        return jsonify({'error': 'Your staff account is not linked to a staff profile.'}), 404

    trek = Trek.query.filter_by(assigned_staff_id=staff.id).first()
    participants = []
    if trek:
        bookings = Booking.query.filter(
            Booking.trek_id == trek.id,
            Booking.status.in_(('Booked', 'Completed')),
        ).order_by(Booking.booking_date.asc()).all()
        for booking in bookings:
            user = db.session.get(User, booking.user_id)
            if user:
                participants.append({
                    'booking_id': booking.id,
                    'username': user.username,
                    'email': user.email,
                    'booking_date': booking.booking_date.isoformat() if booking.booking_date else None,
                })

    return jsonify({
        'staff': {'id': staff.id, 'name': staff.name, 'phone': staff.phone},
        'trek': trek_summary(trek) if trek else None,
        'participants': participants,
        'participants_count': len(participants),
    })


@app.patch('/api/staff/treks/<int:trek_id>/status')
@role_required('staff')
def update_assigned_trek_status(trek_id):
    user_id = int(get_jwt_identity())
    staff = Staff.query.filter_by(user_id=user_id).first()
    trek = db.session.get(Trek, trek_id)
    if not staff or not trek or trek.assigned_staff_id != staff.id:
        return jsonify({'error': 'This trek is not assigned to your staff account.'}), 403

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data or set(data) - {'status', 'available_slots'}:
        return jsonify({'error': 'Provide a valid trek status or available slot count.'}), 400

    status = data.get('status')
    if 'status' in data:
        if status not in ('Open', 'Closed', 'Started', 'Completed'):
            return jsonify({'error': 'Choose Open, Closed, Started, or Completed.'}), 400

    parsed_slots = None
    if 'available_slots' in data:
        slots = data['available_slots']
        try:
            parsed_slots = int(slots)
        except (TypeError, ValueError):
            return jsonify({'error': 'Available slots must be a whole number greater than or equal to zero.'}), 400
        if (
            isinstance(slots, bool)
            or parsed_slots < 0
            or (isinstance(slots, float) and not slots.is_integer())
            or (isinstance(slots, str) and str(parsed_slots) != slots.strip())
        ):
            return jsonify({'error': 'Available slots must be a whole number greater than or equal to zero.'}), 400

    if status is not None:
        trek.status = status
    if parsed_slots is not None:
        trek.available_slots = parsed_slots

    if trek.status == 'Completed':
        Booking.query.filter_by(trek_id=trek.id, status='Booked').update(
            {'status': 'Completed'},
            synchronize_session=False,
        )
    db.session.commit()
    invalidate_available_treks()
    return jsonify({
        'message': 'Trek details updated.',
        'status': trek.status,
        'available_slots': trek.available_slots,
    })


@app.get('/api/admin/treks')
@role_required('admin')
def admin_list_treks():
    query = request.args.get('q', '').strip()
    treks_query = Trek.query
    if query:
        term = f'%{query}%'
        treks_query = treks_query.filter(or_(
            Trek.name.ilike(term),
            Trek.location.ilike(term),
            Trek.difficulty.ilike(term),
            Trek.status.ilike(term),
        ))
    treks = treks_query.order_by(Trek.start_date.asc()).all()
    return jsonify([trek_summary(trek) for trek in treks])


@app.post('/api/admin/treks')
@role_required('admin')
def admin_create_trek():
    data, error = parse_trek_payload(request.get_json(silent=True))
    if error or data is None:
        return jsonify({'error': error or 'Complete all required trek details.'}), 400
    if find_duplicate_trek(data):
        return jsonify({
            'error': 'A trek with the same name, location, start date, and end date is already registered.',
        }), 409

    trek = Trek(**data)
    db.session.add(trek)
    db.session.commit()
    invalidate_available_treks()
    return jsonify(trek_summary(trek)), 201


@app.patch('/api/admin/treks/<int:trek_id>')
@role_required('admin')
def admin_update_trek(trek_id):
    trek = db.session.get(Trek, trek_id)
    if not trek:
        return jsonify({'error': 'Trek not found.'}), 404
    data, error = parse_trek_payload(request.get_json(silent=True))
    if error or data is None:
        return jsonify({'error': error or 'Complete all required trek details.'}), 400
    if find_duplicate_trek(data, exclude_trek_id=trek.id):
        return jsonify({
            'error': 'A trek with the same name, location, start date, and end date is already registered.',
        }), 409
    for field, value in data.items():
        setattr(trek, field, value)
    if trek.status == 'Completed':
        Booking.query.filter_by(trek_id=trek.id, status='Booked').update(
            {'status': 'Completed'},
            synchronize_session=False,
        )
    db.session.commit()
    invalidate_available_treks()
    return jsonify(trek_summary(trek))


@app.delete('/api/admin/treks/<int:trek_id>')
@role_required('admin')
def admin_delete_trek(trek_id):
    trek = db.session.get(Trek, trek_id)
    if not trek:
        return jsonify({'error': 'Trek not found.'}), 404
    if Booking.query.filter_by(trek_id=trek.id).first():
        return jsonify({'error': 'A trek with booking history cannot be removed.'}), 409
    for staff in Staff.query.filter_by(assigned_trek=trek.id).all():
        staff.assigned_trek = None
    db.session.delete(trek)
    db.session.commit()
    invalidate_available_treks()
    return jsonify({'message': 'Trek removed.'})


@app.get('/api/admin/staff')
@role_required('admin')
def admin_list_staff():
    query = request.args.get('q', '').strip()
    staff_query = Staff.query.outerjoin(User, Staff.user_id == User.id)
    if query:
        term = f'%{query}%'
        staff_query = staff_query.filter(or_(
            Staff.name.ilike(term),
            Staff.phone.ilike(term),
            User.username.ilike(term),
            User.email.ilike(term),
        ))
    result = []
    for staff in staff_query.order_by(Staff.name.asc()).all():
        user = db.session.get(User, staff.user_id) if staff.user_id else None
        trek = db.session.get(Trek, staff.assigned_trek) if staff.assigned_trek else None
        result.append({
            'id': staff.id,
            'name': staff.name,
            'phone': staff.phone,
            'username': user.username if user else None,
            'email': user.email if user else None,
            'active': user.active if user else False,
            'blacklisted': user.blacklisted if user else False,
            'assigned_trek_id': staff.assigned_trek,
            'assigned_trek_name': trek.name if trek else None,
        })
    return jsonify(result)


@app.patch('/api/admin/staff/<int:staff_id>')
@role_required('admin')
def admin_update_staff(staff_id):
    staff = db.session.get(Staff, staff_id)
    if not staff:
        return jsonify({'error': 'Staff profile not found.'}), 404
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Invalid input.'}), 400
    name = data.get('name', staff.name)
    phone = data.get('phone', staff.phone)
    if not isinstance(name, str) or not isinstance(phone, str) or not name.strip() or not phone.strip():
        return jsonify({'error': 'Enter a staff name and phone number.'}), 400
    staff.name = name.strip()
    staff.phone = phone.strip()
    db.session.commit()
    invalidate_available_treks()
    return jsonify({'id': staff.id, 'name': staff.name, 'phone': staff.phone})


@app.get('/api/admin/users')
@role_required('admin')
def admin_list_users():
    query = request.args.get('q', '').strip()
    users_query = User.query.outerjoin(Staff, Staff.user_id == User.id)
    if query:
        term = f'%{query}%'
        users_query = users_query.filter(or_(
            User.username.ilike(term),
            User.email.ilike(term),
            User.role.ilike(term),
            Staff.name.ilike(term),
            Staff.phone.ilike(term),
        ))
    results = []
    for user in users_query.order_by(User.role.asc(), User.username.asc()).all():
        staff = Staff.query.filter_by(user_id=user.id).first() if user.role == 'staff' else None
        results.append({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'active': user.active,
            'blacklisted': user.blacklisted,
            'staff_id': staff.id if staff else None,
            'staff_name': staff.name if staff else None,
        })
    return jsonify(results)


@app.get('/api/admin/bookings')
@role_required('admin')
def admin_list_bookings():
    query = request.args.get('q', '').strip()
    bookings_query = Booking.query.join(Trek, Booking.trek_id == Trek.id).join(
        User,
        Booking.user_id == User.id,
    )
    if query:
        term = f'%{query}%'
        bookings_query = bookings_query.filter(or_(
            User.username.ilike(term),
            User.email.ilike(term),
            Trek.name.ilike(term),
            Trek.location.ilike(term),
            Booking.status.ilike(term),
            Booking.payment_status.ilike(term),
        ))

    return jsonify([
        {
            'id': booking.id,
            'status': booking.status,
            'payment_status': booking.payment_status,
            'booking_date': booking.booking_date.isoformat() if booking.booking_date else None,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
            },
            'trek': {
                'id': trek.id,
                'name': trek.name,
                'location': trek.location,
                'difficulty': trek.difficulty,
                'duration': trek.duration,
                'status': trek.status,
                'start_date': trek.start_date.isoformat(),
                'end_date': trek.end_date.isoformat(),
            },
        }
        for booking, trek, user in bookings_query
        .with_entities(Booking, Trek, User)
        .order_by(Booking.booking_date.desc(), Booking.id.desc())
        .all()
    ])


@app.patch('/api/admin/users/<int:user_id>/status')
@role_required('admin')
def admin_update_user_status(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found.'}), 404
    if user.role == 'admin':
        return jsonify({'error': 'Administrator accounts cannot be deactivated or blacklisted here.'}), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return jsonify({'error': 'Choose an account status to update.'}), 400
    if set(data) - {'active', 'blacklisted'}:
        return jsonify({'error': 'Only active and blacklisted status values can be updated.'}), 400
    if any(not isinstance(value, bool) for value in data.values()):
        return jsonify({'error': 'Account status values must be true or false.'}), 400
    for field in ('active', 'blacklisted'):
        if field in data:
            setattr(user, field, data[field])
    db.session.commit()

    return jsonify({
        'id': user.id,
        'active': user.active,
        'blacklisted': user.blacklisted,
    })


@app.get('/api/admin/reports')
@role_required('admin')
def admin_reports():
    return jsonify({
        'users': User.query.filter_by(role='trekker').count(),
        'staff': User.query.filter_by(role='staff').count(),
        'total_treks': Trek.query.count(),
        'open_treks': Trek.query.filter_by(status='Open').count(),
        'completed_treks': Trek.query.filter_by(status='Completed').count(),
        'total_bookings': Booking.query.count(),
        'active_bookings': Booking.query.filter_by(status='Booked').count(),
        'completed_bookings': Booking.query.filter_by(status='Completed').count(),
        'cancelled_bookings': Booking.query.filter_by(status='Cancelled').count(),
    })


@app.post('/api/admin/staff')
@role_required('admin')
def admin_create_staff():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Invalid input.'}), 400

    name = data.get('name')
    phone = data.get('phone')
    username = data.get('username')
    email = data.get('email')
    password = data.get('password', '')
    if not all((
        isinstance(name, str),
        isinstance(phone, str),
        isinstance(username, str),
        isinstance(email, str),
        isinstance(password, str),
    )):
        return jsonify({'error': 'Enter staff details and a password with at least 8 characters.'}), 400
    assert isinstance(name, str) and isinstance(phone, str) and isinstance(username, str)
    assert isinstance(email, str)
    name, phone, username = name.strip(), phone.strip(), username.strip()
    email = email.strip().lower()
    if not all((name, phone, username)) or '@' not in email or len(password) < 8:
        return jsonify({'error': 'Enter staff details and a password with at least 8 characters.'}), 400

    assigned_trek_id = data.get('assigned_trek_id')
    assigned_trek = None
    if assigned_trek_id not in (None, ''):
        try:
            assigned_trek = db.session.get(Trek, int(assigned_trek_id))
        except (TypeError, ValueError):
            assigned_trek = None
        if not assigned_trek:
            return jsonify({'error': 'The selected trek does not exist.'}), 400

    user = User()
    user.role = 'staff'
    user.password = generate_password_hash(password)
    user.username = username
    user.email = email
    db.session.add(user)
    try:
        db.session.flush()
        staff = Staff()
        staff.user_id = user.id
        staff.name = name
        staff.phone = phone
        staff.assigned_trek = assigned_trek.id if assigned_trek else None
        db.session.add(staff)
        db.session.flush()
        if assigned_trek:
            current_staff = db.session.get(Staff, assigned_trek.assigned_staff_id) if assigned_trek.assigned_staff_id else None
            if current_staff and current_staff.assigned_trek == assigned_trek.id:
                current_staff.assigned_trek = None
            assigned_trek.assigned_staff_id = staff.id
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'That username or email is already registered.'}), 409

    invalidate_available_treks()
    return jsonify({
        'id': staff.id,
        'name': staff.name,
        'username': user.username,
        'assigned_trek_id': staff.assigned_trek,
    }), 201


@app.patch('/api/admin/treks/<int:trek_id>/assignment')
@role_required('admin')
def assign_trek_staff(trek_id):
    trek = db.session.get(Trek, trek_id)
    if not trek:
        return jsonify({'error': 'Trek not found.'}), 404

    data = request.get_json(silent=True)
    staff_id = data.get('staff_id') if isinstance(data, dict) else None
    staff = None
    if staff_id not in (None, ''):
        try:
            staff = db.session.get(Staff, int(staff_id))
        except (TypeError, ValueError):
            staff = None
        if not staff:
            return jsonify({'error': 'The selected staff profile does not exist.'}), 400

    if trek.assigned_staff_id:
        previous_staff = db.session.get(Staff, trek.assigned_staff_id)
        if previous_staff and previous_staff.assigned_trek == trek.id:
            previous_staff.assigned_trek = None

    trek.assigned_staff_id = staff.id if staff else None
    if staff:
        if staff.assigned_trek and staff.assigned_trek != trek.id:
            previous_trek = db.session.get(Trek, staff.assigned_trek)
            if previous_trek and previous_trek.assigned_staff_id == staff.id:
                previous_trek.assigned_staff_id = None
        staff.assigned_trek = trek.id

    db.session.commit()
    invalidate_available_treks()
    return jsonify(trek_summary(trek))


@app.get('/')
@jwt_required()
def home():
    return jsonify({'message': 'Trekking management API is running.'})


if __name__ == '__main__':
    with app.app_context():
        initialize_database()
    app.run(debug=True)
