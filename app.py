import os
from flask import Flask, render_template, request, jsonify, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from models import db, User, Trek, Booking
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Initialize Database
db.init_app(app)

with app.app_context():
    db.create_all()
    # Programmatically create default Admin if not exists (Mandatory requirement)
    admin_user = User.query.filter_by(role='admin').first()
    if not admin_user:
        hashed_pw = generate_password_hash('admin123')
        default_admin = User( 
            username='admin@trek.com',
            email='admin@trek.com',
            password_hash=hashed_pw,
            full_name='System Administrator',
            phone='9999999999',
            role='admin',
            is_active_status=True
        )
        db.session.add(default_admin)
        db.session.commit()
        print("Default Admin created successfully: admin@trek.com / admin123")


# --- HELPER DECORATORS FOR ROLE-BASED ACCESS ---
def login_required(role=None):
    def decorator(f):
        def wrapped(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': 'Unauthorized. Please login.'}), 401
            user = User.query.get(session['user_id'])
            if not user or not user.is_active_status:
                session.clear()
                return jsonify({'error': 'Account is inactive or blacklisted.'}), 403
            if role and user.role != role:
                return jsonify({'error': 'Access denied for this role.'}), 403
            return f(*args, **kwargs)
        wrapped.__name__ = f.__name__
        return wrapped
    return decorator


# --- FRONTEND ROUTE ---
@app.route('/')
def index():
    return render_template('index.html')


# ================= AUTHENTICATION APIS =================

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    full_name = data.get('full_name')
    phone = data.get('phone')

    if User.query.filter((User.username == username) | (User.email == email)).first():
        return jsonify({'error': 'Username or Email already exists!'}), 400

    new_user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password),
        full_name=full_name,
        phone=phone,
        role='user',  # Only regular users can self-register
        is_active_status=True
    )
    db.session.add(new_user)
    db.session.commit()
    return jsonify({'message': 'User registered successfully!'}), 201


@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'error': 'Invalid email or password'}), 401

    if not user.is_active_status:
        return jsonify({'error': 'Your account has been deactivated or blacklisted.'}), 403

    session['user_id'] = user.id
    session['role'] = user.role

    return jsonify({
        'message': 'Login successful',
        'role': user.role,
        'user': {
            'id': user.id,
            'full_name': user.full_name,
            'email': user.email,
            'role': user.role
        }
    }), 200


@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out successfully'}), 200


# ================= ADMIN APIS =================

@app.route('/api/admin/stats', methods=['GET'])
@login_required(role='admin')
def admin_stats():
    total_treks = Trek.query.count()
    total_users = User.query.filter_by(role='user').count()
    total_staff = User.query.filter_by(role='staff').count()
    total_bookings = Booking.query.count()

    recent_bookings = Booking.query.order_by(Booking.booking_date.desc()).limit(5).all()
    bookings_data = [{
        'id': b.id,
        'user_name': b.user.full_name,
        'trek_name': b.trek.name,
        'date': b.booking_date.strftime('%Y-%m-%d'),
        'status': b.status
    } for b in recent_bookings]

    return jsonify({
        'total_treks': total_treks,
        'total_users': total_users,
        'total_staff': total_staff,
        'total_bookings': total_bookings,
        'recent_bookings': bookings_data
    }), 200


@app.route('/api/admin/treks', methods=['GET', 'POST'])
@login_required(role='admin')
def admin_manage_treks():
    if request.method == 'GET':
        treks = Trek.query.all()
        return jsonify([{
            'id': t.id,
            'name': t.name,
            'location': t.location,
            'difficulty': t.difficulty,
            'duration_days': t.duration_days,
            'total_slots': t.total_slots,
            'available_slots': t.available_slots,
            'status': t.status,
            'start_date': t.start_date,
            'end_date': t.end_date,
            'assigned_staff_id': t.assigned_staff_id
        } for t in treks]), 200

    data = request.get_json()
    new_trek = Trek(
        name=data.get('name'),
        location=data.get('location'),
        description=data.get('description'),
        difficulty=data.get('difficulty'),
        duration_days=int(data.get('duration_days')),
        total_slots=int(data.get('total_slots')),
        available_slots=int(data.get('total_slots')),
        start_date=data.get('start_date'),
        end_date=data.get('end_date'),
        status=data.get('status', 'Open'),
        assigned_staff_id=data.get('assigned_staff_id')
    )
    db.session.add(new_trek)
    db.session.commit()
    return jsonify({'message': 'Trek created successfully!'}), 201


@app.route('/api/admin/staff', methods=['GET', 'POST'])
@login_required(role='admin')
def admin_manage_staff():
    if request.method == 'GET':
        staff_members = User.query.filter_by(role='staff').all()
        return jsonify([{
            'id': s.id,
            'full_name': s.full_name,
            'email': s.email,
            'phone': s.phone,
            'is_active': s.is_active_status,
            'assigned_treks_count': len(s.assigned_treks)
        } for s in staff_members]), 200

    data = request.get_json()
    new_staff = User(
        username=data.get('email'),
        email=data.get('email'),
        password_hash=generate_password_hash(data.get('password')),
        full_name=data.get('full_name'),
        phone=data.get('phone'),
        role='staff',
        is_active_status=True
    )
    db.session.add(new_staff)
    db.session.commit()
    return jsonify({'message': 'Trek staff created successfully!'}), 201


@app.route('/api/admin/users', methods=['GET'])
@login_required(role='admin')
def admin_get_users():
    users = User.query.filter_by(role='user').all()
    return jsonify([{
        'id': u.id,
        'full_name': u.full_name,
        'email': u.email,
        'phone': u.phone,
        'is_active': u.is_active_status
    } for u in users]), 200


@app.route('/api/admin/user/<int:user_id>/toggle-status', methods=['POST'])
@login_required(role='admin')
def admin_toggle_user_status(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active_status = not user.is_active_status
    db.session.commit()
    return jsonify({'message': f'User status updated to Active={user.is_active_status}'}), 200


# ================= TREK STAFF APIS =================

@app.route('/api/staff/treks', methods=['GET'])
@login_required(role='staff')
def staff_assigned_treks():
    staff_id = session['user_id']
    treks = Trek.query.filter_by(assigned_staff_id=staff_id).all()
    return jsonify([{
        'id': t.id,
        'name': t.name,
        'location': t.location,
        'difficulty': t.difficulty,
        'available_slots': t.available_slots,
        'total_slots': t.total_slots,
        'status': t.status,
        'start_date': t.start_date,
        'end_date': t.end_date,
        'participants_count': len(t.bookings)
    } for t in treks]), 200


@app.route('/api/staff/trek/<int:trek_id>', methods=['PUT'])
@login_required(role='staff')
def staff_update_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != session['user_id']:
        return jsonify({'error': 'Unauthorized to manage this trek'}), 403

    data = request.get_json()
    trek.status = data.get('status', trek.status)
    trek.available_slots = int(data.get('available_slots', trek.available_slots))
    db.session.commit()
    return jsonify({'message': 'Trek updated successfully!'}), 200


@app.route('/api/staff/trek/<int:trek_id>/participants', methods=['GET'])
@login_required(role='staff')
def staff_trek_participants(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != session['user_id']:
        return jsonify({'error': 'Unauthorized'}), 403

    participants = [{
        'booking_id': b.id,
        'user_name': b.user.full_name,
        'email': b.user.email,
        'phone': b.user.phone,
        'booking_status': b.status
    } for b in trek.bookings]

    return jsonify(participants), 200


# ================= USER (TREKKER) APIS =================

@app.route('/api/treks', methods=['GET'])
def browse_treks():
    """AllTrails-style search and filtering endpoint"""
    difficulty = request.args.get('difficulty')
    location = request.args.get('location')
    search = request.args.get('search')

    query = Trek.query.filter(Trek.status == 'Open')
    if difficulty and difficulty != 'All':
        query = query.filter(Trek.difficulty == difficulty)
    if location and location != 'All':
        query = query.filter(Trek.location.ilike(f'%{location}%'))
    if search:
        query = query.filter(Trek.name.ilike(f'%{search}%'))

    treks = query.all()
    return jsonify([{
        'id': t.id,
        'name': t.name,
        'location': t.location,
        'description': t.description,
        'difficulty': t.difficulty,
        'duration_days': t.duration_days,
        'available_slots': t.available_slots,
        'start_date': t.start_date,
        'end_date': t.end_date
    } for t in treks]), 200


@app.route('/api/bookings', methods=['GET', 'POST'])
@login_required(role='user')
def handle_bookings():
    user_id = session['user_id']
    if request.method == 'GET':
        bookings = Booking.query.filter_by(user_id=user_id).all()
        return jsonify([{
            'id': b.id,
            'trek_name': b.trek.name,
            'location': b.trek.location,
            'start_date': b.trek.start_date,
            'end_date': b.trek.end_date,
            'booking_date': b.booking_date.strftime('%Y-%m-%d'),
            'status': b.status
        } for b in bookings]), 200

    data = request.get_json()
    trek_id = data.get('trek_id')
    trek = Trek.query.get_or_404(trek_id)

    # Validation checks
    if trek.status != 'Open':
        return jsonify({'error': 'Trek is not open for booking.'}), 400
    if trek.available_slots <= 0:
        return jsonify({'error': 'No available slots left for this trek.'}), 400
    
    existing = Booking.query.filter_by(user_id=user_id, trek_id=trek_id, status='Booked').first()
    if existing:
        return jsonify({'error': 'You have already booked this trek.'}), 400

    # Create booking & decrement slot
    new_booking = Booking(user_id=user_id, trek_id=trek_id, status='Booked')
    trek.available_slots -= 1
    
    db.session.add(new_booking)
    db.session.commit()
    return jsonify({'message': 'Trek booked successfully!'}), 201


@app.route('/api/bookings/<int:booking_id>/cancel', methods=['POST'])
@login_required(role='user')
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != session['user_id']:
        return jsonify({'error': 'Unauthorized'}), 403

    if booking.status == 'Booked':
        booking.status = 'Cancelled'
        booking.trek.available_slots += 1
        db.session.commit()
        return jsonify({'message': 'Booking cancelled successfully.'}), 200
    return jsonify({'error': 'Booking cannot be cancelled.'}), 400


if __name__ == '__main__':
    app.run(debug=True, port=5000)