from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import os
import secrets
from functools import wraps
from datetime import datetime
import json
from translations import get_translation, get_all_translations

# ------------------- Flask App Configuration ------------------- #
app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['DATABASE'] = 'data/electro_fahes.db'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Ensure folders exist
os.makedirs('data', exist_ok=True)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('static/css', exist_ok=True)
os.makedirs('static/images/technicians', exist_ok=True)
os.makedirs('static/images/inverters', exist_ok=True)
os.makedirs('static/images/products', exist_ok=True)

# ------------------- Database Functions ------------------- #
def get_db():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    # Users table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_verified INTEGER DEFAULT 0,
            verification_token TEXT,
            language TEXT DEFAULT 'en',
            theme TEXT DEFAULT 'dark',
            inverter_company TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    # Add missing columns if needed
    cursor = conn.cursor()
    columns = [col[1] for col in cursor.execute("PRAGMA table_info(users)").fetchall()]
    if 'language' not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'en'")
    if 'theme' not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN theme TEXT DEFAULT 'dark'")
    if 'inverter_company' not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN inverter_company TEXT")
    conn.commit()

    # Service Requests table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS service_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            inverter_model TEXT,
            image_path TEXT,
            diagnosis TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
    """)
    # Technicians table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS technicians (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialty TEXT,
            phone TEXT,
            email TEXT,
            location TEXT,
            experience_years INTEGER,
            image_path TEXT,
            rating REAL DEFAULT 5.0
        );
    """)
    # Insert demo technicians if empty
    if conn.execute("SELECT COUNT(*) FROM technicians").fetchone()[0] == 0:
        demo_techs = [
            ('Ahmad Hassan', 'Solar Inverter Specialist', '+96170123456', 'ahmad@electro.com', 'Sidon', 8, None, 4.9),
            ('Sarah Khalil', 'Electrical Systems Engineer', '+96171234567', 'sarah@electro.com', 'Tyre', 6, None, 4.8),
            ('Karim Fares', 'Power Electronics Expert', '+96176345678', 'karim@electro.com', 'Nabatieh', 10, None, 5.0),
            ('Layla Mansour', 'Renewable Energy Technician', '+96103456789', 'layla@electro.com', 'Saida', 5, None, 4.7)
        ]
        conn.executemany("""
            INSERT INTO technicians (name, specialty, phone, email, location, experience_years, image_path, rating)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, demo_techs)
    conn.commit()
    conn.close()

# ------------------- Utility Functions ------------------- #
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            lang = session.get('language', 'en')
            flash(get_translation(lang, 'msg_login_required'), 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def verified_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            lang = session.get('language', 'en')
            flash(get_translation(lang, 'msg_login_required'), 'warning')
            return redirect(url_for('login'))
        if not session.get('is_verified'):
            lang = session.get('language', 'en')
            flash(get_translation(lang, 'msg_verify_email'), 'warning')
            return redirect(url_for('ai_advisor'))
        return f(*args, **kwargs)
    return decorated

# ------------------- Context Processor ------------------- #
@app.context_processor
def inject_globals():
    return {
        'current_year': datetime.now().year,
        't': lambda key: get_translation(session.get('language', 'en'), key),
        'current_theme': session.get('theme', 'dark')
    }

# ------------------- Routes ------------------- #
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('ai_advisor'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    lang = session.get('language', 'en')
    if 'user_id' in session:
        return redirect(url_for('ai_advisor'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not full_name or not email or not password:
            flash(get_translation(lang, 'msg_all_fields_required'), 'error')
            return redirect(url_for('register'))
        if len(password) < 6:
            flash(get_translation(lang, 'msg_password_length'), 'error')
            return redirect(url_for('register'))

        token = secrets.token_urlsafe(32)
        conn = get_db()
        try:
            conn.execute("""
                INSERT INTO users (full_name, email, password_hash, verification_token, language, theme)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (full_name, email, generate_password_hash(password), token, lang, 'dark'))
            conn.commit()
            flash(get_translation(lang, 'msg_account_created'), 'success')
            # Optional: auto-verify for testing
            conn.execute("UPDATE users SET is_verified = 1 WHERE email = ?", (email,))
            conn.commit()
        except sqlite3.IntegrityError:
            flash(get_translation(lang, 'msg_email_exists'), 'error')
            return redirect(url_for('register'))
        finally:
            conn.close()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    lang = session.get('language', 'en')
    if 'user_id' in session:
        return redirect(url_for('ai_advisor'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['full_name']
            session['is_verified'] = bool(user['is_verified'])
            session['user_email'] = user['email']
            session['language'] = user['language'] if user['language'] else 'en'
            session['theme'] = user['theme'] if user['theme'] else 'dark'
            flash(get_translation(session['language'], 'msg_welcome_back').format(name=user['full_name']), 'success')
            return redirect(url_for('ai_advisor'))
        else:
            flash(get_translation(lang, 'msg_wrong_credentials'), 'error')

    return render_template('login.html')

@app.route('/logout')
def logout():
    lang = session.get('language', 'en')
    name = session.get('user_name', 'User')
    session.clear()
    flash(get_translation(lang, 'msg_goodbye').format(name=name), 'info')
    return redirect(url_for('index'))

@app.route('/home')
def home():
    if 'user_id' in session:
        return redirect(url_for('ai_advisor'))
    return render_template('index.html')

# ------------------- Settings ------------------- #
@app.route('/settings', methods=['GET', 'POST'])
@verified_required
def settings():
    lang = session.get('language', 'en')
    conn = get_db()
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_name':
            new_name = request.form.get('full_name', '').strip()
            if new_name:
                conn.execute("UPDATE users SET full_name = ? WHERE id = ?", (new_name, session['user_id']))
                conn.commit()
                session['user_name'] = new_name
                flash(get_translation(lang, 'msg_name_updated'), 'success')
            else:
                flash(get_translation(lang, 'msg_name_empty'), 'error')
        elif action == 'update_theme':
            new_theme = request.form.get('theme')
            if new_theme in ['light', 'dark']:
                conn.execute("UPDATE users SET theme = ? WHERE id = ?", (new_theme, session['user_id']))
                conn.commit()
                session['theme'] = new_theme
                flash(get_translation(lang, 'msg_theme_updated'), 'success')
        elif action == 'update_language':
            new_lang = request.form.get('language')
            if new_lang in ['en', 'ar']:
                conn.execute("UPDATE users SET language = ? WHERE id = ?", (new_lang, session['user_id']))
                conn.commit()
                session['language'] = new_lang
                flash(get_translation(new_lang, 'msg_language_updated'), 'success')
        elif action == 'update_inverter':
            inverter_company = request.form.get('inverter_company', '').strip()
            if inverter_company:
                conn.execute("UPDATE users SET inverter_company = ? WHERE id = ?", 
                             (inverter_company, session['user_id']))
                conn.commit()
                session['inverter_company'] = inverter_company
                flash(get_translation(lang, 'msg_inverter_updated'), 'success')
            else:
                flash(get_translation(lang, 'msg_inverter_empty'), 'error')
        conn.close()
        return redirect(url_for('settings'))
    user = conn.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    conn.close()
    return render_template('settings.html', user=dict(user) if user else {}, 
                           current_language=session.get('language', 'en'),
                           current_theme=session.get('theme', 'dark'))

# ------------------- Language & Theme Routes ------------------- #
@app.route('/change-language/<lang>')
def change_language(lang):
    if lang in ['en', 'ar']:
        session['language'] = lang
        if 'user_id' in session:
            conn = get_db()
            conn.execute("UPDATE users SET language = ? WHERE id = ?", (lang, session['user_id']))
            conn.commit()
            conn.close()
    return redirect(request.referrer or url_for('index'))

@app.route('/change-theme/<theme>')
def change_theme(theme):
    if theme in ['light', 'dark']:
        session['theme'] = theme
        if 'user_id' in session:
            conn = get_db()
            conn.execute("UPDATE users SET theme = ? WHERE id = ?", (theme, session['user_id']))
            conn.commit()
            conn.close()
    return redirect(request.referrer or url_for('index'))

# ------------------- AI Advisor ------------------- #
@app.route('/ai-advisor', methods=['GET', 'POST'])
@verified_required
def ai_advisor():
    lang = session.get('language', 'en')
    result = None
    error = None
    if request.method == 'POST':
        inverter_model = request.form.get('inverter_model', '').strip()
        image = request.files.get('image')
        if not inverter_model:
            error = get_translation(lang, 'error_no_model')
        elif not image or image.filename == '':
            error = get_translation(lang, 'error_no_image')
        elif not allowed_file(image.filename):
            error = get_translation(lang, 'error_invalid_file')
        else:
            try:
                filename = secure_filename(f"{session['user_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{image.filename}")
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                image.save(filepath)
                conn = get_db()
                user = conn.execute("SELECT inverter_company FROM users WHERE id = ?", (session['user_id'],)).fetchone()
                inverter_company = user['inverter_company'] if user and user['inverter_company'] else 'Unknown'
                diagnosis = generate_diagnosis(inverter_model, filepath, inverter_company)
                conn.execute("""
                    INSERT INTO service_requests (user_id, inverter_model, image_path, diagnosis, status)
                    VALUES (?, ?, ?, ?, ?)
                """, (session['user_id'], inverter_model, filepath, diagnosis, 'completed'))
                conn.commit()
                conn.close()
                result = {'model': inverter_model, 'diagnosis': diagnosis, 'image_path': filepath}
                flash(get_translation(lang, 'msg_diagnosis_complete'), 'success')
            except Exception as e:
                error = f'{get_translation(lang, "error_processing")}: {str(e)}'
                flash(error, 'error')
    return render_template('ai_advisor.html', result=result, error=error)

# ------------------- Diagnosis Function ------------------- #
def generate_diagnosis(model, image_path, inverter_company):
    import random
    company_errors = {
        'growatt': [
            {'issue': 'PV Isolation Low', 'severity': 'High', 'solution': 'Check PV panel connections.', 'estimated_cost': '$80-200'},
            {'issue': 'Battery Over-Discharge Protection', 'severity': 'Medium', 'solution': 'Check battery health.', 'estimated_cost': '$50-150'},
        ],
        'felicity': [
            {'issue': 'Grid Voltage Out of Range', 'severity': 'Medium', 'solution': 'Install stabilizer.', 'estimated_cost': '$100-250'},
            {'issue': 'Output Overload', 'severity': 'High', 'solution': 'Reduce load.', 'estimated_cost': '$40-100'},
        ],
        'sako': [
            {'issue': 'DC Over-Voltage Protection', 'severity': 'High', 'solution': 'Check voltage levels.', 'estimated_cost': '$60-180'},
            {'issue': 'Fan Failure Warning', 'severity': 'Low', 'solution': 'Replace cooling fan.', 'estimated_cost': '$30-80'},
        ],
        'sorotech': [
            {'issue': 'Temperature Protection Activated', 'severity': 'Medium', 'solution': 'Check cooling system.', 'estimated_cost': '$40-120'},
            {'issue': 'Communication Error', 'severity': 'Low', 'solution': 'Check cables.', 'estimated_cost': '$20-60'},
        ],
        'deye': [
            {'issue': 'Battery Voltage Low', 'severity': 'Medium', 'solution': 'Check battery connections.', 'estimated_cost': '$50-150'},
            {'issue': 'PV Reverse Connection', 'severity': 'High', 'solution': 'Correct PV panel polarity.', 'estimated_cost': '$70-200'},
        ],
        'raggie': [
            {'issue': 'Grid Frequency Out of Range', 'severity': 'Medium', 'solution': 'Check grid connection.', 'estimated_cost': '$60-160'},
            {'issue': 'Inverter Overload', 'severity': 'High', 'solution': 'Reduce load.', 'estimated_cost': '$50-150'},
        ],
        'daxtromn': [
            {'issue': 'MPPT Tracking Failure', 'severity': 'Medium', 'solution': 'Check PV connections.', 'estimated_cost': '$80-220'},
            {'issue': 'Battery Over Temperature', 'severity': 'High', 'solution': 'Improve ventilation.', 'estimated_cost': '$60-180'},
        ]
    }
    company_key = inverter_company.lower() if inverter_company else ''
    errors = company_errors.get(company_key, [
        {'issue': 'Generic Inverter Error', 'severity': 'Medium', 'solution': 'Contact technician.', 'estimated_cost': '$50-150'},
        {'issue': 'System Check Required', 'severity': 'Low', 'solution': 'Perform maintenance check.', 'estimated_cost': '$30-80'},
    ])
    diagnosis = random.choice(errors)
    diagnosis['company'] = inverter_company
    diagnosis['model'] = model
    return json.dumps(diagnosis, indent=2)

# ------------------- Other Routes ------------------- #
@app.route('/technicians')
@verified_required
def technicians():
    conn = get_db()
    techs = conn.execute("SELECT * FROM technicians ORDER BY rating DESC").fetchall()
    conn.close()
    return render_template('technicians.html', technicians=techs)

@app.route('/videos')
@verified_required
def videos():
    videos = [
        {'title': 'Solar Inverter Basics', 'description': 'Learn the fundamentals', 'url': 'https://www.youtube.com/embed/dQw4w9WgXcQ', 'duration': '10:32'},
        {'title': 'Troubleshooting Errors', 'description': 'Fix common inverter issues', 'url': 'https://www.youtube.com/embed/dQw4w9WgXcQ', 'duration': '15:45'},
        {'title': 'Battery Maintenance', 'description': 'Tips for long battery life', 'url': 'https://www.youtube.com/embed/dQw4w9WgXcQ', 'duration': '8:20'},
        {'title': 'Installation Guide', 'description': 'Best setup practices', 'url': 'https://www.youtube.com/embed/dQw4w9WgXcQ', 'duration': '22:15'},
    ]
    return render_template('videos.html', videos=videos)

@app.route('/shop')
@verified_required
def shop():
    products = []
    return render_template('shop.html', products=products)

# ------------------- Error Handlers ------------------- #
@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', error_code=404, error_message="Page not found.", is_logged_in='user_id' in session), 404

@app.errorhandler(500)
def internal_error(e):
    return render_template('error.html', error_code=500, error_message="Internal server error.", is_logged_in='user_id' in session), 500

# ------------------- Main ------------------- #
if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 8080))
    app.run(debug=True, host='0.0.0.0', port=port)
