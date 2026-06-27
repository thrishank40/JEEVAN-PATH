from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, Response
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from datetime import timedelta
import os
import csv
import io

# Load environment variables before any os.getenv calls
load_dotenv()

from core.auth import register_user, verify_user
from core.data_processing import process_and_store_csv, get_all_villages
from core.routing_engine import optimize_routes
from core.resource_allocation import allocate_resources
from core.priority_engine import calculate_priority_score, is_emergency_override
from core.models import initialize_database, log_activity, get_recent_activity

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', os.urandom(24).hex())
app.permanent_session_lifetime = timedelta(hours=2)

# 🔹 Initialize DB automatically
initialize_database()

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'data')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max upload


# ── Session Management ──────────────────────────────────
@app.before_request
def make_session_permanent():
    session.permanent = True


# ── Error Handlers ───────────────────────────────────────
@app.errorhandler(404)
def not_found(e):
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Endpoint not found'}), 404
    return render_template('error.html', code=404, message='Page not found'), 404


@app.errorhandler(500)
def server_error(e):
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Internal server error'}), 500
    return render_template('error.html', code=500, message='Internal server error'), 500


@app.errorhandler(413)
def file_too_large(e):
    return jsonify({'success': False, 'message': 'File too large. Maximum size is 5MB.'}), 413


# ── Auth Helper ──────────────────────────────────────────
def login_required(f):
    """Decorator to protect routes that require authentication."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'username' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Unauthorized'}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ── Page Routes ──────────────────────────────────────────
@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash("Please enter both username and password.", 'error')
            return render_template('login.html')

        if verify_user(username, password):
            session['username'] = username
            log_activity(username, 'login', 'User logged in')
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials", 'error')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash("Please enter both username and password.", 'error')
            return render_template('register.html')

        if len(password) < 6:
            flash("Password must be at least 6 characters.", 'error')
            return render_template('register.html')

        success, msg = register_user(username, password)
        if success:
            flash("Registration successful. Please login.", 'success')
            return redirect(url_for('login'))
        else:
            flash(msg, 'error')

    return render_template('register.html')


@app.route('/logout')
def logout():
    username = session.get('username', 'unknown')
    log_activity(username, 'logout', 'User logged out')
    session.pop('username', None)
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    maps_api_key = os.getenv('GOOGLE_MAPS_API_KEY', '')
    return render_template('dashboard.html',
                           username=session['username'],
                           maps_api_key=maps_api_key)


# ── API Routes ───────────────────────────────────────────
@app.route('/api/upload_csv', methods=['POST'])
@login_required
def upload_csv():
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file part'})

    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No selected file'})

    if file and file.filename.endswith('.csv'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        success, msg = process_and_store_csv(filepath)
        if success:
            log_activity(session['username'], 'upload', f'Uploaded {filename}: {msg}')
        return jsonify({'success': success, 'message': msg})

    return jsonify({'success': False, 'message': 'Invalid file type. Must be .csv'})


@app.route('/api/optimize', methods=['GET'])
@login_required
def optimize():
    num_clinics = request.args.get('clinics', 2, type=int)
    num_clinics = max(1, min(num_clinics, 10))  # Clamp between 1-10

    villages = get_all_villages()
    if not villages:
        return jsonify({'error': 'No village data found. Please upload dataset first.'})

    routes, metrics = optimize_routes(villages, num_clinics=num_clinics)
    resources = allocate_resources(villages)

    log_activity(session['username'], 'optimize',
                 f'Optimized routes for {len(villages)} villages with {num_clinics} clinics')

    return jsonify({
        'routes': routes,
        'metrics': metrics,
        'resources': resources
    })


@app.route('/api/emergency_override', methods=['POST'])
@login_required
def emergency_override():
    data = request.get_json()
    if not data or 'village_id' not in data:
        return jsonify({'error': 'Missing village_id'}), 400

    village_id = data.get('village_id')
    if not isinstance(village_id, int):
        return jsonify({'error': 'village_id must be an integer'}), 400

    villages = get_all_villages()
    if not villages:
        return jsonify({'error': 'No village data found.'}), 400

    # Find and override the target village severity
    target_found = False
    for v in villages:
        if v['id'] == village_id:
            v['severity_index'] = 10.0  # Force max severity for emergency
            target_found = True
            break

    if not target_found:
        return jsonify({'error': f'Village with ID {village_id} not found.'}), 404

    num_clinics = data.get('clinics', 2)
    routes, metrics = optimize_routes(villages, num_clinics=num_clinics)
    resources = allocate_resources(villages)

    target_name = next((v['name'] for v in villages if v['id'] == village_id), 'Unknown')
    log_activity(session['username'], 'emergency',
                 f'Emergency override for village: {target_name} (ID: {village_id})')

    return jsonify({
        'routes': routes,
        'metrics': metrics,
        'resources': resources
    })


@app.route('/api/villages', methods=['GET'])
@login_required
def api_villages():
    villages = get_all_villages()

    # Compute priority for each village
    for v in villages:
        v['priority'] = calculate_priority_score(v, 1.0)
        v['emergency'] = is_emergency_override(v)

    # Search filter
    search = request.args.get('search', '').strip().lower()
    if search:
        villages = [v for v in villages if search in v['name'].lower()]

    # Severity filter
    min_severity = request.args.get('min_severity', type=float)
    if min_severity is not None:
        villages = [v for v in villages if v['severity_index'] >= min_severity]

    # Sort
    sort_by = request.args.get('sort', 'priority')
    reverse = request.args.get('order', 'desc') == 'desc'
    if sort_by in ('priority', 'population', 'severity_index', 'name', 'current_cases'):
        villages = sorted(villages, key=lambda x: x.get(sort_by, 0), reverse=reverse)

    return jsonify(villages)


@app.route('/api/export', methods=['GET'])
@login_required
def export_data():
    villages = get_all_villages()
    if not villages:
        return jsonify({'error': 'No data to export'}), 400

    # Compute priority
    for v in villages:
        v['priority'] = round(calculate_priority_score(v, 1.0), 4)
        v['emergency'] = is_emergency_override(v)

    # Build CSV
    output = io.StringIO()
    fieldnames = ['id', 'name', 'lat', 'lng', 'population', 'severity_index',
                  'growth_rate', 'vulnerable_pct', 'road_risk', 'weather_risk',
                  'current_cases', 'priority', 'emergency']
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
    writer.writeheader()
    writer.writerows(villages)

    log_activity(session['username'], 'export', f'Exported {len(villages)} villages')

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=jeevanpath_export.csv'}
    )


@app.route('/api/activity', methods=['GET'])
@login_required
def api_activity():
    activities = get_recent_activity(limit=50)
    return jsonify(activities)


if __name__ == '__main__':
    app.run(debug=True, port=5000)