import os
import csv
from datetime import datetime, timedelta
from celery import Celery
from models import db, User, Trek, Booking
from config import Config

# Initialize Celery
celery = Celery(
    'tasks',
    broker=Config.CELERY_BROKER_URL,
    backend=Config.CELERY_RESULT_BACKEND
)

def make_celery(app):
    celery.conf.update(app.config)
    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    celery.Task = ContextTask
    return celery


# --- 1. SCHEDULED JOB: DAILY REMINDERS ---
@celery.task(name='tasks.daily_reminders')
def daily_reminders():
    """Send daily reminders to users about upcoming treks starting tomorrow."""
    tomorrow = (datetime.utcnow() + timedelta(days=1)).strftime('%Y-%m-%d')
    upcoming_treks = Trek.query.filter_by(start_date=tomorrow).all()
    
    reminder_count = 0
    for trek in upcoming_treks:
        for booking in trek.bookings:
            if booking.status == 'Booked':
                user = booking.user
                # Here you can integrate Mailpit/SMTP or Google Chat webhook
                print(f"[REMINDER] Email to {user.email}: Your trek '{trek.name}' starts tomorrow ({trek.start_date})! Get ready.")
                reminder_count += 1
                
    return f"Daily reminders sent successfully to {reminder_count} users."


# --- 2. SCHEDULED JOB: MONTHLY ACTIVITY REPORT (FOR ADMIN) ---
@celery.task(name='tasks.monthly_activity_report')
def monthly_activity_report():
    """Generate a monthly activity report for Admin on the first day of every month."""
    total_treks = Trek.query.count()
    total_users = User.query.filter_by(role='user').count()
    total_bookings = Booking.query.count()
    
    admin = User.query.filter_by(role='admin').first()
    if admin:
        html_report = f"""
        <html>
            <body style="font-family: Arial, sans-serif;">
                <h2>Monthly Trekking Activity Report</h2>
                <p>Generated on: {datetime.utcnow().strftime('%Y-%m-%d')}</p>
                <ul>
                    <li><b>Total Treks Conducted:</b> {total_treks}</li>
                    <li><b>Total Registered Users (Trekkers):</b> {total_users}</li>
                    <li><b>Total Bookings Processed:</b> {total_bookings}</li>
                </ul>
                <p>Please check the admin dashboard for detailed analytics.</p>
            </body>
        </html>
        """
        # In production, send via Flask-Mail to admin.email
        print(f"[MONTHLY REPORT SENT TO ADMIN: {admin.email}] \n{html_report}")
        
    return "Monthly activity report generated and sent to admin."


# --- 3. USER-TRIGGERED ASYNC JOB: EXPORT BOOKING HISTORY AS CSV ---
@celery.task(name='tasks.export_user_bookings_csv')
def export_user_bookings_csv(user_id):
    """Triggered from user dashboard to export trekking history into a CSV file."""
    user = User.query.get(user_id)
    if not user:
        return "User not found."
        
    bookings = Booking.query.filter_by(user_id=user_id).all()
    
    # Ensure exports folder exists
    os.makedirs('exports', exist_ok=True)
    filename = f"exports/user_{user_id}_trekking_history.csv"
    
    with open(filename, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['User ID', 'Trek Name', 'Location', 'Booking Status', 'Start Date', 'End Date'])
        for b in bookings:
            writer.writerow([
                user.id,
                b.trek.name,
                b.trek.location,
                b.status,
                b.trek.start_date,
                b.trek.end_date
            ])
            
    print(f"[CSV EXPORT] Booking history generated for user {user.full_name} at {filename}")
    return filename