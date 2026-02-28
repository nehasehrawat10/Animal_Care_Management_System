from flask import Flask, render_template, request, redirect, jsonify, url_for, session, flash
import sqlite3
import os
from werkzeug.utils import secure_filename
import re
import uuid
app = Flask(__name__)
app.secret_key = "your_secret_key_here"

# === File Uploads ===
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# === Owner Credentials ===
OWNER_USERNAME = "admin"
OWNER_PASSWORD = "admin123"

import os
import sqlite3

# === DATABASE INITIALIZATION ===
def init_db():
    """Initialize the main database with users, facts, doctors, and messages."""
    if not os.path.exists('database.db'):
        conn = sqlite3.connect('database.db')
        c = conn.cursor()

        # === USERS TABLE ===
        c.execute('''CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )''')

        # === FACTS TABLE ===
        c.execute('''CREATE TABLE facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            fact TEXT NOT NULL,
            image_url TEXT
        )''')

        # === DOCTORS TABLE ===
        c.execute('''CREATE TABLE doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            achievements TEXT,
            image_file TEXT,
            password TEXT NOT NULL DEFAULT 'doctor123'
        )''')

        # === MESSAGES TABLE ===
        c.execute('''CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT NOT NULL,
            receiver TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )''')

        # === DEFAULT DOCTOR RECORDS ===
        doctors = [
            ("Dr. Ramesh Kumar", "ramesh@example.com", 
             "Veterinary Surgeon, Delhi - 15+ years experience", "DrRamesh.jpg", "1234"),
            ("Dr. Meera Nair", "meera@example.com", 
             "Animal Nutrition Expert, Kerala - Specializes in dogs & cats", "DrMeera.png", "1234"),
            ("Dr. Arjun Patel", "arjun@example.com", 
             "Equine Specialist, Pune - Horse and livestock care", "DrArjun.png", "1234"),
            ("Dr. Priya Singh", "priya@example.com", 
             "Exotic Pet Consultant, Mumbai - Birds & reptiles", "DrPriya.jpg", "1234")
        ]
        c.executemany('''INSERT INTO doctors 
                         (name, email, achievements, image_file, password) 
                         VALUES (?, ?, ?, ?, ?)''', doctors)

        conn.commit()
        conn.close()
        print("✅ Database created successfully with doctors and users.")
    else:
        print("ℹ️ Database already exists — skipped recreation.")


def init_market_db():
    """Initialize marketplace tables: listings, wishlist, and orders."""
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # === LISTINGS TABLE ===
    c.execute('''CREATE TABLE IF NOT EXISTS listings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        animal TEXT NOT NULL,
        breed_name TEXT NOT NULL,
        price REAL NOT NULL,
        place TEXT NOT NULL,
        image_url TEXT,
        seller TEXT NOT NULL
    )''')

    # === WISHLIST TABLE ===
    c.execute('''CREATE TABLE IF NOT EXISTS wishlist (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        listing_id INTEGER NOT NULL
    )''')

    # === ORDERS TABLE ===
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        listing_id INTEGER NOT NULL,
        status TEXT DEFAULT 'Pending',
        payment_status TEXT DEFAULT 'Pending',
        payment_id TEXT
    )''')

    conn.commit()
    conn.close()
    print("✅ Marketplace tables ready.")


def update_orders_table():
    """Ensure all expected columns exist in orders table."""
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    try:
        c.execute("ALTER TABLE orders ADD COLUMN payment_status TEXT DEFAULT 'Pending'")
    except sqlite3.OperationalError:
        pass  # Already exists

    try:
        c.execute("ALTER TABLE orders ADD COLUMN payment_id TEXT")
    except sqlite3.OperationalError:
        pass  # Already exists

    conn.commit()
    conn.close()
    print("✅ Orders table updated with payment columns.")


# === INITIALIZE ALL DATABASE COMPONENTS ===
init_db()
init_market_db()
update_orders_table()
print("🎉 All database setup completed successfully.")

# === ROUTES ===
@app.route('/')
def index():
    return render_template('index.html')


# === REGISTER ===
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()
        if not username or not password:
            flash("Please fill all fields!", "error")
            return redirect(url_for('register'))

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            flash("Registered successfully! Please log in.", "success")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("Username already exists!", "error")
        conn.close()
    return render_template('register.html')


# === LOGIN ===
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if username == OWNER_USERNAME and password == OWNER_PASSWORD:
            session['username'] = OWNER_USERNAME
            session['is_owner'] = True
            return redirect(url_for('owner_dashboard'))

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session['username'] = username
            session['is_owner'] = False
            return redirect(url_for('profile'))
        else:
            flash("Invalid username or password!", "error")
    return render_template('login.html')


# === PROFILE ===
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'username' not in session:
        return redirect(url_for('login'))

    username = session['username']
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    if request.method == 'POST':
        fact = request.form.get('fact', '').strip()
        image_file = request.files.get('image_file')
        if not fact:
            flash("Please enter a fact.", "error")
            return redirect(url_for('profile'))
        image_url = None
        if image_file and image_file.filename != '':
            filename = secure_filename(image_file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image_file.save(filepath)
            image_url = url_for('static', filename=f'uploads/{filename}')
        c.execute("INSERT INTO facts (username, fact, image_url) VALUES (?, ?, ?)", (username, fact, image_url))
        conn.commit()
    c.execute("SELECT * FROM facts ORDER BY id DESC")
    facts = c.fetchall()
    conn.close()
    return render_template('profile.html', username=username, facts=facts)

# === DELETE FACT ===
@app.route('/delete_fact/<int:fact_id>', methods=['POST'])
def delete_fact(fact_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    username = session['username']
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("DELETE FROM facts WHERE id=? AND username=?", (fact_id, username))
    conn.commit()
    conn.close()
    flash("Fact deleted!", "success")
    return redirect(url_for('profile'))
# === DOCTOR LOGIN ===
@app.route('/doctor_login', methods=['GET', 'POST'])
def doctor_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT * FROM doctors WHERE email=? AND password=?", (email, password))
        doctor = c.fetchone()
        conn.close()

        if doctor:
            session['doctor_name'] = doctor[1]  # store doctor name
            flash('Login successful!', 'success')
            return redirect(url_for('doctor_dashboard'))
        else:
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('doctor_login'))

    return render_template('doctor_login.html')


# === DOCTOR DASHBOARD ===
@app.route('/doctor_dashboard')
def doctor_dashboard():
    if 'doctor_name' not in session:
        return redirect(url_for('doctor_login'))

    doctor_name = session['doctor_name']
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT DISTINCT sender FROM messages WHERE receiver=? ORDER BY timestamp DESC", (doctor_name,))
    senders = [row[0] for row in c.fetchall()]
    conn.close()

    return render_template('doctor_dashboard.html', doctor_name=doctor_name, senders=senders)


# === CHAT HANDLING ===
@app.route('/send_message', methods=['POST'])
def send_message():
    sender = session.get('username') or session.get('doctor_name')
    receiver = request.form.get('receiver')
    message = request.form.get('message')

    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("INSERT INTO messages (sender, receiver, message) VALUES (?, ?, ?)", (sender, receiver, message))
    conn.commit()
    conn.close()
    return ("", 204)


@app.route('/get_messages/<receiver>')
def get_messages(receiver):
    sender = session.get('username') or session.get('doctor_name')
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''SELECT sender, message, timestamp FROM messages 
                 WHERE (sender=? AND receiver=?) OR (sender=? AND receiver=?) 
                 ORDER BY timestamp ASC''', (sender, receiver, receiver, sender))
    messages = c.fetchall()
    conn.close()
    return jsonify(messages)

@app.route('/rescue')
def rescue():
    return render_template('rescue.html')

# === ROUTINES ===
@app.route('/routine')
def routine():
    return render_template('routine.html')

@app.route('/routine/cats')
def routine_cats():
    return render_template('routine_cats.html')

@app.route('/routine/dogs')
def routine_dogs():
    return render_template('routine_dogs.html')

@app.route('/routine/cows')
def routine_cows():
    return render_template('routine_cows.html')

@app.route('/routine/bulls')
def routine_bulls():
    return render_template('routine_bulls.html')

@app.route('/routine/deers')
def routine_deers():
    return render_template('routine_deers.html')

@app.route('/routine/monkeys')
def routine_monkeys():
    return render_template('routine_monkeys.html')

@app.route('/routine/pigs')
def routine_pigs():
    return render_template('routine_pigs.html')

@app.route('/routine/horses')
def routine_horses():
    return render_template('routine_horses.html')

@app.route('/routine/buffalos')
def routine_buffalos():
    return render_template('routine_buffalos.html')

# === ALL ANIMALS ===
@app.route('/all_animals')
def all_animals():
    if 'username' not in session:
        flash("Please log in to view all animals.", "error")
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT * FROM listings")
    rows = c.fetchall()
    conn.close()

    animals = {}
    for r in rows:
        animal_type, breed_name, price, place, image_url, seller, listing_id = r[1], r[2], r[3], r[4], r[5], r[6], r[0]
        if animal_type not in animals:
            animals[animal_type] = []
        animals[animal_type].append({
            "id": listing_id,
            "breed_name": breed_name,
            "price": price,
            "place": place,
            "seller": seller,
            "image_url": image_url or "/static/default.jpg"
        })
    return render_template('all_animals.html', animals=animals)
@app.route('/orders')
def orders():
    if 'username' not in session:
        return redirect(url_for('login'))

    username = session['username']

    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # Ensure orders table exists
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    listing_id INTEGER NOT NULL,
                    status TEXT DEFAULT 'Pending',
                    payment_id TEXT,
                    payment_status TEXT DEFAULT 'Pending'
                )''')

    # Join listings + orders
    c.execute('''
        SELECT 
            orders.id,             -- [0] order id
            listings.animal,       -- [1]
            listings.breed_name,   -- [2]
            listings.price,        -- [3]
            listings.place,        -- [4]
            listings.image_url,    -- [5]
            listings.seller,       -- [6]
            orders.status,         -- [7]
            orders.payment_status  -- [8]
        FROM listings
        JOIN orders ON listings.id = orders.listing_id
        WHERE orders.username=?
    ''', (username,))
    items = c.fetchall()
    conn.close()

    return render_template('orders.html', items=items)
@app.route('/cancel_order/<int:order_id>', methods=['POST'])
def cancel_order(order_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    username = session['username']

    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # Verify that the order belongs to the logged-in user
    c.execute("SELECT id FROM orders WHERE id=? AND username=?", (order_id, username))
    order = c.fetchone()

    if order:
        # Delete the order from the database
        c.execute("DELETE FROM orders WHERE id=? AND username=?", (order_id, username))
        conn.commit()
        flash("Order removed successfully!", "success")
    else:
        flash("Order not found or unauthorized action.", "error")

    conn.close()
    return redirect(url_for('orders'))

# === PAYMENT PAGE ===
# @app.route('/payment')
# def payment():
#     return render_template('payment.html')
@app.route('/payment/<int:listing_id>', methods=['GET', 'POST'])
def payment(listing_id):
    if 'username' not in session:
        flash("Please log in to continue.", "error")
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT * FROM listings WHERE id=?", (listing_id,))
    item = c.fetchone()
    conn.close()

    if not item:
        flash("Item not found!", "danger")
        return redirect(url_for('all_animals'))

    if request.method == 'POST':
        username = session['username']
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("""
            INSERT INTO orders (username, listing_id, status, payment_status)
            VALUES (?, ?, 'Pending', 'Paid')
        """, (username, listing_id))
        conn.commit()
        conn.close()

        flash("✅ Payment successful! Your order has been placed.", "success")
        return redirect(url_for('my_orders'))

    return render_template('payment.html', item=item)



# === OWNER DASHBOARD ===
@app.route('/owner')
def owner_dashboard():
    if 'is_owner' not in session or not session['is_owner']:
        flash("Access denied! Owner login required.", "error")
        session.clear()
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM users")
    total_users = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM listings")
    total_listings = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM orders")
    total_orders = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM wishlist")
    total_wishlist = c.fetchone()[0]

    c.execute("SELECT username FROM users ORDER BY id DESC LIMIT 10")
    recent_users = [row[0] for row in c.fetchall()]

    c.execute("SELECT animal, breed_name, price FROM listings ORDER BY id DESC LIMIT 10")
    recent_listings = c.fetchall()

    c.execute("""SELECT orders.username, listings.breed_name, listings.price
                 FROM orders
                 JOIN listings ON orders.listing_id = listings.id
                 ORDER BY orders.id DESC LIMIT 10""")
    recent_orders = c.fetchall()

    c.execute("""SELECT wishlist.username, listings.breed_name
                 FROM wishlist
                 JOIN listings ON wishlist.listing_id = listings.id
                 ORDER BY wishlist.id DESC LIMIT 10""")
    recent_wishlist = c.fetchall()

    conn.close()

    return render_template(
        'owner.html',
        total_users=total_users,
        total_listings=total_listings,
        total_orders=total_orders,
        total_wishlist=total_wishlist,
        recent_users=recent_users,
        recent_listings=recent_listings,
        recent_orders=recent_orders,
        recent_wishlist=recent_wishlist
    )
# === TREATMENT PAGE ===
@app.route('/treatment')
def treatment():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT name, achievements, image_file FROM doctors")
    doctors = c.fetchall()
    conn.close()
    return render_template("treatment.html", doctors=doctors)

@app.route('/listing')
def listing():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT * FROM listings")
    rows = c.fetchall()
    conn.close()

    animals = {}
    for r in rows:
        listing_id, animal, breed, price, place, image, seller = r
        if animal not in animals:
            animals[animal] = []
        animals[animal].append({
            "id": listing_id,
            "name": breed,
            "price": price,
            "place": place,
            "image": image or "/static/default.jpg",
            "seller": seller
        })

    return render_template('listing.html', animals=animals)

# === REMOVE FROM WISHLIST ===
@app.route('/wishlist/remove/<int:listing_id>', methods=['POST'])
def remove_from_wishlist(listing_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    username = session['username']

    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # Remove the item from the wishlist for this user
    c.execute("DELETE FROM wishlist WHERE username=? AND listing_id=?", (username, listing_id))
    conn.commit()
    conn.close()

    return jsonify({"success": True})
# === ADD NEW LISTING ===
@app.route('/add_listing', methods=['GET', 'POST'])
def add_listing():
    if 'username' not in session:
        flash("Please log in to add a listing.", "error")
        return redirect(url_for('login'))

    if request.method == 'POST':
        animal = request.form['animal_type']
        breed = request.form['breed_name']
        price = request.form['price']
        place = request.form['place']
        image = request.files['image']
        seller = session['username']

        filename = secure_filename(image.filename)
        image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        image_url = url_for('static', filename=f'uploads/{filename}')

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("INSERT INTO listings (animal, breed_name, price, place, image_url, seller) VALUES (?, ?, ?, ?, ?, ?)",
                  (animal, breed, price, place, image_url, seller))
        conn.commit()
        conn.close()
        flash("Listing added successfully!", "success")
        return redirect(url_for('listing'))

    return render_template('add_listing.html')

# === WISHLIST ===
@app.route('/wishlist')
def wishlist():
    if 'username' not in session:
        return redirect(url_for('login'))

    username = session['username']
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("""SELECT listings.* FROM listings 
                 JOIN wishlist ON listings.id = wishlist.listing_id 
                 WHERE wishlist.username=?""", (username,))
    items = c.fetchall()
    conn.close()
    return render_template('wishlist.html', items=items)

@app.route('/wishlist/add/<int:listing_id>', methods=['POST'])
def wishlist_add(listing_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    username = session['username']
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("INSERT INTO wishlist (username, listing_id) VALUES (?, ?)", (username, listing_id))
    conn.commit()
    conn.close()
    return ("", 204)
# === LOGOUT ===
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)
