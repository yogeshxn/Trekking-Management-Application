import csv
from datetime import datetime, timedelta
from email.message import EmailMessage
from html import escape
import os
from pathlib import Path
import smtplib
import ssl
from zoneinfo import ZoneInfo

from sqlalchemy import func

from app import app, db
from celery_app import celery_app
from models import Booking, Trek, User


def send_email(recipient, subject, text_body, html_body):
    host = os.environ.get('TMA_SMTP_HOST')
    sender = os.environ.get('TMA_EMAIL_FROM')
    if not host or not sender:
        raise RuntimeError('Configure TMA_SMTP_HOST and TMA_EMAIL_FROM to deliver email.')

    message = EmailMessage()
    message['Subject'] = subject
    message['From'] = sender
    message['To'] = recipient
    message.set_content(text_body)
    message.add_alternative(html_body, subtype='html')

    port = int(os.environ.get('TMA_SMTP_PORT', '587'))
    username = os.environ.get('TMA_SMTP_USERNAME')
    password = os.environ.get('TMA_SMTP_PASSWORD')
    use_ssl = os.environ.get('TMA_SMTP_USE_SSL', '').lower() in ('1', 'true', 'yes')
    use_starttls = os.environ.get('TMA_SMTP_STARTTLS', 'true').lower() in ('1', 'true', 'yes')
    smtp_class = smtplib.SMTP_SSL if use_ssl else smtplib.SMTP
    with smtp_class(host, port, timeout=30) as server:
        if not use_ssl and use_starttls:
            server.starttls(context=ssl.create_default_context())
        if username:
            server.login(username, password or '')
        server.send_message(message)


def local_today():
    timezone = ZoneInfo(os.environ.get('TMA_TIMEZONE', 'UTC'))
    return datetime.now(timezone).date()


@celery_app.task(name='tasks.send_daily_reminders')
def send_daily_reminders():
    with app.app_context():
        tomorrow = local_today() + timedelta(days=1)
        reminders = (
            db.session.query(User, Trek)
            .join(Booking, Booking.user_id == User.id)
            .join(Trek, Booking.trek_id == Trek.id)
            .filter(
                Booking.status == 'Booked',
                Trek.start_date == tomorrow,
                User.role == 'trekker',
                User.active.is_(True),
                User.blacklisted.is_(False),
            )
            .order_by(User.id, Trek.start_date, Trek.name)
            .all()
        )

        per_user = {}
        for user, trek in reminders:
            per_user.setdefault(user, []).append(trek)

        sent = 0
        for user, treks in per_user.items():
            lines = []
            html_treks = []
            for trek in treks:
                date_text = f'{trek.start_date.isoformat()} - {trek.end_date.isoformat()}'
                instructions = trek.description.strip() or 'Please follow your guide’s instructions.'
                lines.append(
                    f'{trek.name} ({trek.location}) — {date_text}\nInstructions: {instructions}'
                )
                html_treks.append(
                    '<li><strong>{name}</strong> — {location}<br>{dates}<br>'
                    '<strong>Instructions:</strong> {instructions}</li>'.format(
                        name=escape(trek.name),
                        location=escape(trek.location),
                        dates=escape(date_text),
                        instructions=escape(instructions),
                    )
                )
            send_email(
                user.email,
                'Reminder: your trek starts tomorrow',
                'Your upcoming trek reminder:\n\n' + '\n\n'.join(lines),
                '<html><body><h1>Your trek starts tomorrow</h1><ul>'
                + ''.join(html_treks)
                + '</ul></body></html>',
            )
            sent += 1
        return {'date': tomorrow.isoformat(), 'recipients': sent}


def previous_month_bounds(reference_date):
    month_start = reference_date.replace(day=1)
    previous_month_end = month_start - timedelta(days=1)
    return previous_month_end.replace(day=1), month_start


def build_monthly_activity_report(reference_date=None):
    reference_date = reference_date or local_today()
    period_start, period_end = previous_month_bounds(reference_date)
    completed_treks = Trek.query.filter(
        Trek.status == 'Completed',
        Trek.end_date >= period_start,
        Trek.end_date < period_end,
    ).order_by(Trek.name.asc()).all()
    trek_ids = [trek.id for trek in completed_treks]

    participant_count = 0
    popular = []
    if trek_ids:
        participant_count = db.session.query(func.count(func.distinct(Booking.user_id))).filter(
            Booking.trek_id.in_(trek_ids),
            Booking.status == 'Completed',
        ).scalar() or 0
        popular = db.session.query(
            Trek.name,
            Trek.location,
            func.count(Booking.id).label('participants'),
        ).join(Booking, Booking.trek_id == Trek.id).filter(
            Trek.id.in_(trek_ids),
            Booking.status == 'Completed',
        ).group_by(Trek.id, Trek.name, Trek.location).order_by(
            func.count(Booking.id).desc(),
            Trek.name.asc(),
        ).limit(5).all()

    month_label = period_start.strftime('%B %Y')
    subject = f'Monthly trekking activity report - {month_label}'
    popular_text = '\n'.join(
        f'- {name} ({location}): {count} participant(s)'
        for name, location, count in popular
    ) or 'No completed trek bookings this month.'
    popular_html = ''.join(
        '<li>{} ({}) — {} participant(s)</li>'.format(
            escape(name),
            escape(location),
            count,
        )
        for name, location, count in popular
    ) or '<li>No completed trek bookings this month.</li>'
    text_body = (
        f'Trekking activity report for {month_label}\n'
        f'Treks conducted: {len(completed_treks)}\n'
        f'Users participated: {participant_count}\n'
        f'Popular treks:\n{popular_text}'
    )
    html_body = (
        '<html><body><h1>Trekking activity report</h1>'
        f'<p>Period: {escape(month_label)}</p>'
        f'<p>Treks conducted: <strong>{len(completed_treks)}</strong></p>'
        f'<p>Users participated: <strong>{participant_count}</strong></p>'
        f'<h2>Popular treks</h2><ol>{popular_html}</ol></body></html>'
    )
    return {
        'subject': subject,
        'text_body': text_body,
        'html_body': html_body,
        'treks_conducted': len(completed_treks),
        'users_participated': participant_count,
        'popular_treks': [
            {'name': name, 'location': location, 'participants': count}
            for name, location, count in popular
        ],
        'period_start': period_start,
        'period_end': period_end,
    }


@celery_app.task(name='tasks.send_monthly_activity_report')
def send_monthly_activity_report():
    with app.app_context():
        report = build_monthly_activity_report()
        admin = User.query.filter_by(role='admin', active=True, blacklisted=False).one_or_none()
        if admin is None:
            raise RuntimeError('No active administrator is available to receive the monthly report.')
        send_email(admin.email, report['subject'], report['text_body'], report['html_body'])
        return {
            'period_start': report['period_start'].isoformat(),
            'period_end': report['period_end'].isoformat(),
            'treks_conducted': report['treks_conducted'],
            'users_participated': report['users_participated'],
        }


def create_booking_export(user_id, task_id):
    rows = db.session.query(User.id, Trek.name, Trek.location, Booking.status, Trek.start_date, Trek.end_date).join(
        Booking,
        Booking.user_id == User.id,
    ).join(Trek, Booking.trek_id == Trek.id).filter(
        User.id == user_id,
    ).order_by(Booking.booking_date.asc(), Booking.id.asc()).all()

    export_dir = Path(app.config['EXPORT_DIR'])
    export_dir.mkdir(parents=True, exist_ok=True)
    export_path = export_dir / f'{task_id}.csv'
    with export_path.open('w', newline='', encoding='utf-8-sig') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(['User ID', 'Trek Name', 'Location', 'Booking Status', 'Dates'])
        for row_user_id, trek_name, location, status, start_date, end_date in rows:
            writer.writerow([
                row_user_id,
                trek_name,
                location,
                status,
                f'{start_date.isoformat()} - {end_date.isoformat()}',
            ])
    return {'user_id': user_id, 'path': str(export_path), 'row_count': len(rows)}


@celery_app.task(bind=True, name='tasks.export_booking_history')
def export_booking_history(self, user_id):
    with app.app_context():
        result = create_booking_export(user_id, self.request.id)
        return result
