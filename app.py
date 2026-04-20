from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.utils import secure_filename
import sqlite3
import os
from datetime import datetime, timedelta
import json

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.context_processor
def inject_user():
    if 'user_id' in session:
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        conn.close()
        return {'user': user}
    return {'user': None}

def get_db_connection():
    conn = sqlite3.connect('ridezipp.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            phone_number TEXT NOT NULL,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL,
            profile_picture TEXT NOT NULL,
            reward_points INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS rides (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            driver_id INTEGER NOT NULL,
            from_location TEXT NOT NULL,
            to_location TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            price_per_seat REAL NOT NULL,
            vehicle_type TEXT NOT NULL,
            driving_license TEXT NOT NULL,
            total_seats INTEGER NOT NULL,
            available_seats INTEGER NOT NULL,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (driver_id) REFERENCES users (id)
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ride_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            passengers_count INTEGER NOT NULL,
            passengers_data TEXT NOT NULL,
            total_amount REAL NOT NULL,
            transaction_id TEXT,
            payment_screenshot TEXT,
            payment_status TEXT DEFAULT 'Pending Verification',
            seat_numbers TEXT DEFAULT 'Pending',
            status TEXT DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (ride_id) REFERENCES rides (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS rewards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            ride_id INTEGER NOT NULL,
            points_earned INTEGER NOT NULL,
            reward_type TEXT DEFAULT 'earned',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (ride_id) REFERENCES rides (id)
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS reward_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            transaction_id TEXT NOT NULL,
            transaction_screenshot TEXT,
            status TEXT DEFAULT 'Completed',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def get_Indian_cities():
    return [
        "Hyderabad", "Delhi", "Mumbai", "Bangalore", "Chennai", "Kolkata", "Pune", 
        "Jaipur", "Lucknow", "Ahmedabad", "Chandigarh", "Kochi", "Indore", "Nagpur",
        "Goa", "Agra", "Varanasi", "Udaipur", "Jodhpur", "Mysore", "Coimbatore",
        "Vijayawada", "Visakhapatnam", "Madurai", "Tirupati", "Rajkot", "Bhopal",
        "Bhubaneswar", "Guwahati", "Shillong", "Gangtok", "Imphal", "Aizawl",
        "Agartala", "Kohima", "Itanagar", "Leh", "Srinagar", "Jammu", "Dehradun",
        "Shimla", "Mussoorie", "Nainital", "Haridwar", "Rishikesh", "Amritsar",
        "Ludhiana", "Jalandhar", "Patiala", "Gurgaon", "Noida", "Faridabad",
        "Ghaziabad", "Meerut", "Aurangabad", "Nashik", "Solapur", "Kolhapur",
        "Sangli", "Satara", "Latur", "Ahmednagar", "Jalgaon", "Dhule",
        "Malegaon", "Akola", "Amravati", "Yavatmal", "Wardha", "Bhandara",
        "Gondia", "Chandrapur", "Hingoli", "Parbhani", "Beed", "Osmanabad",
        "Nanded", "Latur", "Ratnagiri", "Sindhudurg", "Raigad", "Thane",
        "Palghar", "Mumbai City", "Mumbai Suburban", "Pune City", "Pune Rural",
        "Satara", "Sangli", "Kolhapur", "Ratnagiri", "Sindhudurg", "Nashik",
        "Ahmednagar", "Jalgaon", "Aurangabad", "Nanded", "Latur", "Osmanabad",
        "Beed", "Parbhani", "Hingoli", "Yavatmal", "Wardha", "Amravati",
        "Buldhana", "Akola", "Washim", "Gondia", "Bhandara", "Chandrapur",
        " Gadchiroli", "Nagpur", "Bhandara", "Gondia", "Wardha", "Nagpur"
    ]

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('home'))
    return render_template('flash.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    email = request.form['email']
    password = request.form['password']
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE email = ? AND password = ?', 
                       (email, password)).fetchone()
    conn.close()
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        return redirect(url_for('home'))
    else:
        flash('Invalid email or password')
        return redirect(url_for('login_page'))

@app.route('/signup')
def signup_page():
    return render_template('signup.html')

@app.route('/signup', methods=['POST'])
def signup():
    email = request.form['email']
    password = request.form['password']
    username = request.form['username']
    full_name = request.form['full_name']
    phone_number = request.form['phone_number']
    age = request.form['age']
    gender = request.form['gender']
    
    if 'profile_picture' not in request.files:
        flash('Profile picture is required')
        return redirect(url_for('signup_page'))
    
    profile_picture = request.files['profile_picture']
    if profile_picture.filename == '':
        flash('Profile picture is required')
        return redirect(url_for('signup_page'))
    
    if profile_picture:
        filename = secure_filename(profile_picture.filename)
        profile_picture.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        conn = get_db_connection()
        try:
            conn.execute('''
                INSERT INTO users (email, password, username, full_name, phone_number, age, gender, profile_picture)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (email, password, username, full_name, phone_number, age, gender, filename))
            conn.commit()
            conn.close()
            flash('Account created successfully! Please login.')
            return redirect(url_for('login_page'))
        except sqlite3.IntegrityError:
            conn.close()
            flash('Email or username already exists')
            return redirect(url_for('signup_page'))

@app.route('/home')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('home.html', cities=get_Indian_cities())

@app.route('/search_rides', methods=['POST'])
def search_rides():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    from_location = request.form['from_location']
    to_location = request.form['to_location']
    date = request.form['date']
    
    conn = get_db_connection()
    current_time = datetime.now().strftime('%H:%M')
    
    rides = conn.execute('''
        SELECT r.*, u.username as driver_name, u.full_name as driver_full_name
        FROM rides r
        JOIN users u ON r.driver_id = u.id
        WHERE r.from_location = ? AND r.to_location = ? AND r.date = ?
        AND r.available_seats > 0
        AND (r.date > ? OR (r.date = ? AND r.time > ?))
        ORDER BY r.time
    ''', (from_location, to_location, date, datetime.now().strftime('%Y-%m-%d'), 
          datetime.now().strftime('%Y-%m-%d'), current_time)).fetchall()
    
    conn.close()
    
    return render_template('search_results.html', rides=rides, from_location=from_location, 
                          to_location=to_location, date=date)

@app.route('/ride/<int:ride_id>')
def ride_details(ride_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    ride = conn.execute('''
        SELECT r.*, u.username as driver_name, u.full_name as driver_full_name
        FROM rides r
        JOIN users u ON r.driver_id = u.id
        WHERE r.id = ?
    ''', (ride_id,)).fetchone()
    conn.close()
    
    if not ride:
        flash('Ride not found')
        return redirect(url_for('home'))
    
    return render_template('ride_details.html', ride=ride)

@app.route('/book_ride/<int:ride_id>', methods=['POST'])
def book_ride(ride_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    passengers_count = int(request.form['passengers_count'])
    passengers_data = []
    
    for i in range(passengers_count):
        passenger = {
            'name': request.form[f'passenger_name_{i}'],
            'gender': request.form[f'passenger_gender_{i}']
        }
        passengers_data.append(passenger)
    
    conn = get_db_connection()
    ride = conn.execute('SELECT * FROM rides WHERE id = ?', (ride_id,)).fetchone()
    
    if ride['available_seats'] < passengers_count:
        flash('Not enough seats available')
        return redirect(url_for('ride_details', ride_id=ride_id))
    
    total_amount = passengers_count * ride['price_per_seat']
    
    conn.execute('''
        INSERT INTO bookings (ride_id, user_id, passengers_count, passengers_data, total_amount)
        VALUES (?, ?, ?, ?, ?)
    ''', (ride_id, session['user_id'], passengers_count, json.dumps(passengers_data), total_amount))
    
    conn.execute('UPDATE rides SET available_seats = ? WHERE id = ?', 
                (ride['available_seats'] - passengers_count, ride_id))
    conn.commit()
    conn.close()
    
    return redirect(url_for('payment_page', ride_id=ride_id))

@app.route('/payment/<int:ride_id>')
def payment_page(ride_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    booking = conn.execute('''
        SELECT b.*, r.from_location, r.to_location, r.date, r.time
        FROM bookings b
        JOIN rides r ON b.ride_id = r.id
        WHERE b.ride_id = ? AND b.user_id = ? AND b.payment_status = 'Pending Verification'
        ORDER BY b.created_at DESC
        LIMIT 1
    ''', (ride_id, session['user_id'])).fetchone()
    conn.close()
    
    if not booking:
        flash('No pending booking found')
        return redirect(url_for('home'))
    
    return render_template('payment.html', booking=booking)

@app.route('/process_payment/<int:ride_id>', methods=['POST'])
def process_payment(ride_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    transaction_id = request.form['transaction_id']
    payment_screenshot = None
    
    if 'payment_screenshot' in request.files:
        file = request.files['payment_screenshot']
        if file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            payment_screenshot = filename
    
    conn = get_db_connection()
    conn.execute('''
        UPDATE bookings SET transaction_id = ?, payment_screenshot = ?
        WHERE ride_id = ? AND user_id = ? AND payment_status = 'Pending Verification'
    ''', (transaction_id, payment_screenshot, ride_id, session['user_id']))
    conn.commit()
    conn.close()
    
    flash('Payment submitted for verification')
    return redirect(url_for('home'))

@app.route('/create_ride')
def create_ride_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('create_ride.html', cities=get_Indian_cities())

@app.route('/create_ride', methods=['POST'])
def create_ride():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    from_location = request.form['from_location']
    to_location = request.form['to_location']
    date = request.form['date']
    time = request.form['time']
    price_per_seat = float(request.form['price_per_seat'])
    vehicle_type = request.form['vehicle_type']
    
    if 'driving_license' not in request.files:
        flash('Driving license is required')
        return redirect(url_for('create_ride_page'))
    
    driving_license = request.files['driving_license']
    if driving_license.filename == '':
        flash('Driving license is required')
        return redirect(url_for('create_ride_page'))
    
    filename = secure_filename(driving_license.filename)
    driving_license.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    
    total_seats = 4 if vehicle_type == '5-seater' else 6
    
    conn = get_db_connection()
    
    # Check if user has sufficient reward points (>= 0)
    user = conn.execute('SELECT reward_points FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    if user['reward_points'] < 0:
        conn.close()
        flash('You cannot create rides with negative reward points. Please add funds to your account.')
        return redirect(url_for('create_ride_page'))
    
    conn.execute('''
        INSERT INTO rides (driver_id, from_location, to_location, date, time, price_per_seat, 
                          vehicle_type, driving_license, total_seats, available_seats)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (session['user_id'], from_location, to_location, date, time, price_per_seat, 
          vehicle_type, filename, total_seats, total_seats))
    conn.commit()
    conn.close()
    
    flash('Ride created successfully!')
    return redirect(url_for('home'))

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    
    return render_template('profile.html', user=user)

@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    
    booked_rides = conn.execute('''
        SELECT b.*, r.from_location, r.to_location, r.date, r.time, u.username as driver_name
        FROM bookings b
        JOIN rides r ON b.ride_id = r.id
        JOIN users u ON r.driver_id = u.id
        WHERE b.user_id = ?
        ORDER BY r.date DESC, r.time DESC
    ''', (session['user_id'],)).fetchall()
    
    created_rides = conn.execute('''
        SELECT r.*, 
               (SELECT COUNT(*) FROM bookings WHERE ride_id = r.id AND payment_status = 'Confirmed') as confirmed_bookings
        FROM rides r
        WHERE r.driver_id = ?
        ORDER BY r.date DESC, r.time DESC
    ''', (session['user_id'],)).fetchall()
    
    rewards = conn.execute('''
        SELECT rw.*, r.from_location, r.to_location, r.date
        FROM rewards rw
        JOIN rides r ON rw.ride_id = r.id
        WHERE rw.user_id = ?
        ORDER BY rw.created_at DESC
    ''', (session['user_id'],)).fetchall()
    
    total_rewards = conn.execute('SELECT SUM(points_earned) as total FROM rewards WHERE user_id = ?', 
                               (session['user_id'],)).fetchone()['total'] or 0
    
    # Get user's current reward points
    user_rewards = conn.execute('SELECT reward_points FROM users WHERE id = ?', 
                               (session['user_id'],)).fetchone()['reward_points'] or 0
    
    conn.close()
    
    return render_template('history.html', booked_rides=booked_rides, created_rides=created_rides, 
                          rewards=rewards, total_rewards=user_rewards)

@app.route('/rewards')
def rewards():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    rewards = conn.execute('''
        SELECT rw.*, r.from_location, r.to_location, r.date
        FROM rewards rw
        JOIN rides r ON rw.ride_id = r.id
        WHERE rw.user_id = ?
        ORDER BY rw.created_at DESC
    ''', (session['user_id'],)).fetchall()
    
    total_rewards = conn.execute('SELECT SUM(points_earned) as total FROM rewards WHERE user_id = ?', 
                               (session['user_id'],)).fetchone()['total'] or 0
    
    # Get user's current reward points
    user_rewards = conn.execute('SELECT reward_points FROM users WHERE id = ?', 
                               (session['user_id'],)).fetchone()['reward_points'] or 0
    
    conn.close()
    
    return render_template('rewards.html', rewards=rewards, total_rewards=user_rewards)

@app.route('/help')
def help():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('help.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login_page'))

@app.route('/manage_bookings/<int:ride_id>')
def manage_bookings(ride_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    
    ride = conn.execute('''
        SELECT r.*, u.username as driver_name
        FROM rides r
        JOIN users u ON r.driver_id = u.id
        WHERE r.id = ? AND r.driver_id = ?
    ''', (ride_id, session['user_id'])).fetchone()
    
    if not ride:
        flash('Ride not found or you are not the driver')
        return redirect(url_for('home'))
    
    bookings = conn.execute('''
        SELECT b.*, u.username, u.full_name, u.phone_number
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        WHERE b.ride_id = ?
        ORDER BY b.created_at
    ''', (ride_id,)).fetchall()
    
    print(f"Debug: Found {len(bookings)} bookings for ride {ride_id}")
    for booking in bookings:
        print(f"Debug: Booking ID {booking['id']}, User {booking['username']}, Status {booking['payment_status']}")
    
    conn.close()
    
    return render_template('manage_bookings.html', ride=ride, bookings=bookings)

@app.route('/verify_payment/<int:booking_id>', methods=['POST'])
def verify_payment(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    action = request.form['action']
    
    conn = get_db_connection()
    
    booking = conn.execute('''
        SELECT b.*, r.driver_id
        FROM bookings b
        JOIN rides r ON b.ride_id = r.id
        WHERE b.id = ? AND r.driver_id = ?
    ''', (booking_id, session['user_id'])).fetchone()
    
    if not booking:
        conn.close()
        flash('Booking not found')
        return redirect(url_for('home'))
    
    if action == 'confirm':
        conn.execute('UPDATE bookings SET payment_status = ? WHERE id = ?', 
                    ('Confirmed', booking_id))
    elif action == 'reject':
        conn.execute('UPDATE bookings SET payment_status = ? WHERE id = ?', 
                    ('Failed', booking_id))
        # Restore available seats
        conn.execute('UPDATE rides SET available_seats = available_seats + ? WHERE id = ?', 
                    (booking['passengers_count'], booking['ride_id']))
    
    conn.commit()
    conn.close()
    
    flash(f'Payment {action}ed')
    return redirect(url_for('manage_bookings', ride_id=booking['ride_id']))

@app.route('/allocate_seats')
def allocate_seats():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    
    # Get rides that have confirmed bookings and haven't had seats allocated yet
    rides = conn.execute('''
        SELECT r.*, u.username as driver_name
        FROM rides r
        JOIN users u ON r.driver_id = u.id
        WHERE EXISTS (
            SELECT 1 FROM bookings b 
            WHERE b.ride_id = r.id 
            AND b.payment_status = 'Confirmed' 
            AND b.seat_numbers = 'Pending'
        )
    ''').fetchall()
    
    seats_allocated = 0
    print(f"Debug: Found {len(rides)} rides for seat allocation")
    
    # Additional debugging - check all bookings
    all_bookings = conn.execute('''
        SELECT b.*, r.from_location, r.to_location, r.status as ride_status
        FROM bookings b
        JOIN rides r ON b.ride_id = r.id
        WHERE b.payment_status = 'Confirmed'
    ''').fetchall()
    
    print(f"Debug: Total confirmed bookings in database: {len(all_bookings)}")
    for booking in all_bookings:
        print(f"Debug: Booking ID {booking['id']}, Ride {booking['ride_id']}, Status {booking['seat_numbers']}, Ride Status {booking['ride_status']}")
    
    for ride in rides:
        print(f"Debug: Processing ride {ride['id']} - {ride['from_location']} to {ride['to_location']}")
        confirmed_bookings = conn.execute('''
            SELECT * FROM bookings
            WHERE ride_id = ? AND payment_status = 'Confirmed' AND seat_numbers = 'Pending'
            ORDER BY created_at
        ''', (ride['id'],)).fetchall()
        
        print(f"Debug: Found {len(confirmed_bookings)} confirmed bookings for ride {ride['id']}")
        
        if confirmed_bookings:
            seat_allocation = allocate_seat_numbers(confirmed_bookings, ride['vehicle_type'])
            print(f"Debug: Seat allocation result: {seat_allocation}")
            
            for booking, seats in seat_allocation.items():
                seat_numbers_str = ','.join(map(str, seats))
                print(f"Debug: Allocating seats {seat_numbers_str} to booking {booking['id']}")
                conn.execute('UPDATE bookings SET seat_numbers = ? WHERE id = ?', 
                           (seat_numbers_str, booking['id']))
                
                # Calculate and award rewards
                points_earned = int(booking['total_amount'] * 0.02)
                conn.execute('''
                    INSERT INTO rewards (user_id, ride_id, points_earned)
                    VALUES (?, ?, ?)
                ''', (booking['user_id'], ride['id'], points_earned))
                seats_allocated += 1
        else:
            print(f"Debug: No confirmed bookings found for ride {ride['id']}")
    
    conn.commit()
    conn.close()
    
    if seats_allocated > 0:
        flash(f'Seat allocation completed! {seats_allocated} bookings updated with seat numbers and reward points awarded.')
    else:
        flash('No pending bookings found for seat allocation.')
    
    return redirect(url_for('history'))

def allocate_seat_numbers(bookings, vehicle_type):
    total_seats = 4 if vehicle_type == '5-seater' else 6
    seats = list(range(1, total_seats + 1))
    
    allocation = {}
    
    # Group bookings by user to seat passengers from same account together
    user_bookings = {}
    for booking in bookings:
        user_id = booking['user_id']
        if user_id not in user_bookings:
            user_bookings[user_id] = []
        user_bookings[user_id].append(booking)
    
    # Allocate seats to each user's bookings
    for user_id, user_booking_list in user_bookings.items():
        passengers_data = []
        for booking in user_booking_list:
            passengers_data.extend(json.loads(booking['passengers_data']))
        
        # Count passengers by gender
        male_count = sum(1 for p in passengers_data if p['gender'].lower() == 'male')
        female_count = sum(1 for p in passengers_data if p['gender'].lower() == 'female')
        
        # Find available seats
        allocated_seats = []
        for seat in seats:
            if seat not in sum(allocation.values(), []):
                allocated_seats.append(seat)
                if len(allocated_seats) == len(passengers_data):
                    break
        
        # Apply gender adjacency rules
        if len(allocated_seats) == len(passengers_data):
            # For simplicity, we'll assign seats as found
            # In a real implementation, you'd check adjacency
            seat_index = 0
            for booking in user_booking_list:
                booking_passengers = json.loads(booking['passengers_data'])
                booking_seats = []
                for _ in booking_passengers:
                    if seat_index < len(allocated_seats):
                        booking_seats.append(allocated_seats[seat_index])
                        seat_index += 1
                allocation[booking] = booking_seats
    
    return allocation

@app.route('/cancel_booking/<int:booking_id>')
def cancel_booking_page(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    booking = conn.execute('''
        SELECT b.*, r.from_location, r.to_location, r.date, r.time, r.driver_id
        FROM bookings b
        JOIN rides r ON b.ride_id = r.id
        WHERE b.id = ? AND b.user_id = ?
    ''', (booking_id, session['user_id'])).fetchone()
    conn.close()
    
    if not booking:
        flash('Booking not found')
        return redirect(url_for('history'))
    
    return render_template('cancel_booking.html', booking=booking)

@app.route('/cancel_booking/<int:booking_id>', methods=['POST'])
def cancel_booking(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    agreed_to_terms = request.form.get('terms_agreed') == 'on'
    if not agreed_to_terms:
        flash('You must agree to the terms and conditions to cancel')
        return redirect(url_for('cancel_booking_page', booking_id=booking_id))
    
    conn = get_db_connection()
    booking = conn.execute('''
        SELECT b.*, r.from_location, r.to_location, r.date, r.time, r.driver_id
        FROM bookings b
        JOIN rides r ON b.ride_id = r.id
        WHERE b.id = ? AND b.user_id = ?
    ''', (booking_id, session['user_id'])).fetchone()
    
    if not booking:
        conn.close()
        flash('Booking not found')
        return redirect(url_for('history'))
    
    # Calculate refund (75% as reward points if payment confirmed)
    refund_points = 0
    if booking['payment_status'] == 'Confirmed':
        refund_points = int(booking['total_amount'] * 0.75)
        
        # Add refund points to user's account
        conn.execute('UPDATE users SET reward_points = reward_points + ? WHERE id = ?', 
                    (refund_points, session['user_id']))
        
        # Record the refund transaction
        conn.execute('''
            INSERT INTO rewards (user_id, ride_id, points_earned, reward_type)
            VALUES (?, ?, ?, ?)
        ''', (session['user_id'], booking['ride_id'], refund_points, 'refund'))
    
    # Update booking status
    conn.execute('UPDATE bookings SET status = ? WHERE id = ?', ('Cancelled', booking_id))
    
    # Restore available seats
    conn.execute('UPDATE rides SET available_seats = available_seats + ? WHERE id = ?', 
                (booking['passengers_count'], booking['ride_id']))
    
    conn.commit()
    conn.close()
    
    if refund_points > 0:
        flash(f'Booking cancelled. {refund_points} reward points refunded as per terms.')
    else:
        flash('Booking cancelled.')
    
    return redirect(url_for('history'))

@app.route('/cancel_ride/<int:ride_id>')
def cancel_ride_page(ride_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    ride = conn.execute('''
        SELECT r.*, u.username as driver_name
        FROM rides r
        JOIN users u ON r.driver_id = u.id
        WHERE r.id = ? AND r.driver_id = ?
    ''', (ride_id, session['user_id'])).fetchone()
    conn.close()
    
    if not ride:
        flash('Ride not found or you are not the driver')
        return redirect(url_for('history'))
    
    return render_template('cancel_ride.html', ride=ride)

@app.route('/cancel_ride/<int:ride_id>', methods=['POST'])
def cancel_ride(ride_id):
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    ride = conn.execute('''
        SELECT r.*, u.username as driver_name
        FROM rides r
        JOIN users u ON r.driver_id = u.id
        WHERE r.id = ? AND r.driver_id = ?
    ''', (ride_id, session['user_id'])).fetchone()
    
    if not ride:
        conn.close()
        flash('Ride not found or you are not the driver')
        return redirect(url_for('history'))
    
    # Get all confirmed bookings for this ride
    bookings = conn.execute('''
        SELECT * FROM bookings
        WHERE ride_id = ? AND payment_status = 'Confirmed'
    ''', (ride_id,)).fetchall()
    
    # Refund 100% to all passengers as reward points
    for booking in bookings:
        refund_points = int(booking['total_amount'])
        
        # Add refund points to passenger's account
        conn.execute('UPDATE users SET reward_points = reward_points + ? WHERE id = ?', 
                    (refund_points, booking['user_id']))
        
        # Record the refund transaction
        conn.execute('''
            INSERT INTO rewards (user_id, ride_id, points_earned, reward_type)
            VALUES (?, ?, ?, ?)
        ''', (booking['user_id'], ride_id, refund_points, 'refund'))
    
    # Apply 200 rupee fine to driver
    conn.execute('UPDATE users SET reward_points = reward_points - 200 WHERE id = ?', 
                (session['user_id'],))
    
    # Record the fine
    conn.execute('''
        INSERT INTO rewards (user_id, ride_id, points_earned, reward_type)
        VALUES (?, ?, ?, ?)
    ''', (session['user_id'], ride_id, -200, 'fine'))
    
    # Update ride status
    conn.execute('UPDATE rides SET status = ? WHERE id = ?', ('Cancelled', ride_id))
    
    # Update all booking statuses
    conn.execute('UPDATE bookings SET status = ? WHERE ride_id = ?', ('Ride Cancelled', ride_id))
    
    conn.commit()
    conn.close()
    
    flash('Ride cancelled. All passengers have been refunded and a 200 point fine has been applied to your account.')
    return redirect(url_for('history'))

@app.route('/add_funds')
def add_funds_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('add_funds.html')

@app.route('/add_funds', methods=['POST'])
def add_funds():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    amount = float(request.form['amount'])
    transaction_id = request.form['transaction_id']
    points_to_add = int(amount)
    
    transaction_screenshot = None
    if 'transaction_screenshot' in request.files:
        file = request.files['transaction_screenshot']
        if file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            transaction_screenshot = filename
    
    conn = get_db_connection()
    
    # Add funds to user's reward points
    conn.execute('UPDATE users SET reward_points = reward_points + ? WHERE id = ?', 
                (points_to_add, session['user_id']))
    
    # Record the transaction
    conn.execute('''
        INSERT INTO reward_transactions (user_id, amount, transaction_id, transaction_screenshot)
        VALUES (?, ?, ?, ?)
    ''', (session['user_id'], amount, transaction_id, transaction_screenshot))
    
    # Record in rewards table
    conn.execute('''
        INSERT INTO rewards (user_id, ride_id, points_earned, reward_type)
        VALUES (?, ?, ?, ?)
    ''', (session['user_id'], 0, points_to_add, 'added'))
    
    conn.commit()
    conn.close()
    
    flash(f'{points_to_add} reward points added to your account successfully!')
    return redirect(url_for('rewards'))

@app.route('/withdraw_funds')
def withdraw_funds_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT reward_points FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    
    return render_template('withdraw_funds.html', available_points=user['reward_points'])

@app.route('/withdraw_funds', methods=['POST'])
def withdraw_funds():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    points_to_withdraw = int(request.form['points'])
    bank_account = request.form['bank_account']
    ifsc_code = request.form['ifsc_code']
    account_holder = request.form['account_holder']
    
    conn = get_db_connection()
    user = conn.execute('SELECT reward_points FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    if points_to_withdraw > user['reward_points']:
        conn.close()
        flash('Insufficient reward points')
        return redirect(url_for('withdraw_funds_page'))
    
    # Deduct points from user account
    conn.execute('UPDATE users SET reward_points = reward_points - ? WHERE id = ?', 
                (points_to_withdraw, session['user_id']))
    
    # Record the withdrawal
    conn.execute('''
        INSERT INTO reward_transactions (user_id, amount, transaction_id, status)
        VALUES (?, ?, ?, ?)
    ''', (session['user_id'], -points_to_withdraw, f'Withdrawal to {bank_account}', 'Pending'))
    
    # Record in rewards table
    conn.execute('''
        INSERT INTO rewards (user_id, ride_id, points_earned, reward_type)
        VALUES (?, ?, ?, ?)
    ''', (session['user_id'], 0, -points_to_withdraw, 'withdrawn'))
    
    conn.commit()
    conn.close()
    
    flash(f'Withdrawal request for {points_to_withdraw} points has been submitted. Amount will be transferred to your bank account within 24 hours.')
    return redirect(url_for('rewards'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
