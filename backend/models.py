from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Index, Text, text

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable = False)
    role = db.Column(db.String(20), nullable = False, default = 'trekker') #admin, trekker, staff
    active = db.Column(db.Boolean, nullable=False, default=True)
    blacklisted = db.Column(db.Boolean, nullable=False, default=False)


class Trek(db.Model):
    __tablename__ = 'treks'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    description = db.Column(Text, nullable=False, default='')
    difficulty = db.Column(db.String(50), nullable=False) # Easy, Moderate, Hard
    duration = db.Column(db.Integer, nullable = False)
    available_slots = db.Column(db.Integer, nullable = False)
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey('staffs.id'), nullable = True)
    status = db.Column(db.String(20), nullable = False, default = 'Pending') # Pending, Approved, Open, Closed, Started, Completed
    start_date = db.Column(db.Date, nullable = False)
    end_date = db.Column(db.Date, nullable = False)


class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key = True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable = False)
    trek_id = db.Column(db.Integer, db.ForeignKey('treks.id'), nullable = False)
    booking_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    status = db.Column(db.String(20), nullable = False, default = 'Booked') # Booked, Cancelled, Completed
    payment_status = db.Column(db.String(20), nullable = True, default = 'Pending') # Pending, Paid

    __table_args__ = (
        Index(
            'uq_booking_active_user_trek',
            'user_id',
            'trek_id',
            unique=True,
            sqlite_where=text("status = 'Booked'"),
            postgresql_where=text("status = 'Booked'"),
        ),
    )


class Staff(db.Model):
    __tablename__ = 'staffs'

    id = db.Column(db.Integer, primary_key = True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=True)
    name = db.Column(db.String(100), nullable = False)
    phone = db.Column(db.String(20), nullable = False)
    assigned_trek = db.Column(db.Integer, db.ForeignKey('treks.id'), nullable = True)
