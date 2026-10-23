from datetime import date, datetime, timezone
from functools import wraps
import os

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from sqlalchemy import inspect, text, update
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from models import Booking, Staff, Trek, User, db

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('TMA_DATABASE_URI', 'sqlite:///tma.db')
app.config['SECRET_KEY'] = '1234'
app.config['JWT_SECRET_KEY'] = 'super-secret-key'

CORS(app)
JWTManager(app)
db.init_app(app)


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
    if status not in ('Open', 'Closed', 'Completed'):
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
    db.session.execute(
        text('CREATE UNIQUE INDEX IF NOT EXISTS ix_staffs_user_id ON staffs (user_id)')
    )
    db.session.execute(
        text('CREATE UNIQUE INDEX IF NOT EXISTS uq_booking_user_trek ON bookings (user_id, trek_id)')
    )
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

    return jsonify({'message': 'Registration successful.'}), 201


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
    if not user or not isinstance(password, str) or not verify_password(user, password):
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
    treks = Trek.query.filter(
        Trek.status == 'Open',
        Trek.start_date >= date.today(),
    ).order_by(Trek.start_date.asc()).all()
    return jsonify([trek_summary(trek) for trek in treks])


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

    booking = Booking.query.filter_by(user_id=user_id, trek_id=trek_id).first()
    if booking and booking.status == 'Booked':
        return jsonify({'error': 'You already have a booking for this trek.'}), 409

    update_result = db.session.execute(
        update(Trek)
        .where(
            Trek.id == trek_id,
            Trek.status == 'Open',
            Trek.available_slots > 0,
        )
        .values(available_slots=Trek.available_slots - 1)
    )
    if getattr(update_result, 'rowcount', 0) != 1:
        db.session.rollback()
        return jsonify({'error': 'This trek is fully booked.'}), 409

    if booking:
        booking.status = 'Booked'
        booking.payment_status = 'Pending'
        booking.booking_date = datetime.now(timezone.utc).replace(tzinfo=None)
    else:
        booking = Booking()
        booking.user_id = user_id
        booking.trek_id = trek_id
        booking.status = 'Booked'
        booking.payment_status = 'Pending'
        db.session.add(booking)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'Could not create the booking. Please check for an existing booking.'}), 409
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
    return jsonify({'message': 'Your booking has been cancelled.'})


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
        bookings = Booking.query.filter_by(trek_id=trek.id, status='Booked').all()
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
    status = data.get('status') if isinstance(data, dict) else None
    if status not in ('Open', 'Closed', 'Completed'):
        return jsonify({'error': 'Choose Open, Closed, or Completed.'}), 400

    trek.status = status
    if status == 'Completed':
        Booking.query.filter_by(trek_id=trek.id, status='Booked').update(
            {'status': 'Completed'},
            synchronize_session=False,
        )
    db.session.commit()
    return jsonify({'message': 'Trek status updated.', 'status': trek.status})


@app.get('/api/admin/treks')
@role_required('admin')
def admin_list_treks():
    treks = Trek.query.order_by(Trek.start_date.asc()).all()
    return jsonify([trek_summary(trek) for trek in treks])


@app.post('/api/admin/treks')
@role_required('admin')
def admin_create_trek():
    data, error = parse_trek_payload(request.get_json(silent=True))
    if error or data is None:
        return jsonify({'error': error or 'Complete all required trek details.'}), 400

    trek = Trek(**data)
    db.session.add(trek)
    db.session.commit()
    return jsonify(trek_summary(trek)), 201


@app.get('/api/admin/staff')
@role_required('admin')
def admin_list_staff():
    result = []
    for staff in Staff.query.order_by(Staff.name.asc()).all():
        user = db.session.get(User, staff.user_id) if staff.user_id else None
        trek = db.session.get(Trek, staff.assigned_trek) if staff.assigned_trek else None
        result.append({
            'id': staff.id,
            'name': staff.name,
            'phone': staff.phone,
            'username': user.username if user else None,
            'assigned_trek_id': staff.assigned_trek,
            'assigned_trek_name': trek.name if trek else None,
        })
    return jsonify(result)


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
    return jsonify(trek_summary(trek))


@app.get('/')
@jwt_required()
def home():
    return jsonify({'message': 'Trekking management API is running.'})


if __name__ == '__main__':
    with app.app_context():
        initialize_database()
        if not User.query.filter_by(username='admin').first():
            admin = User()
            admin.username = 'admin'
            admin.email = 'admin@gmail.com'
            admin.password = generate_password_hash('admin123')
            admin.role = 'admin'
            db.session.add(admin)
            db.session.commit()
    app.run(debug=True)
