from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_file
import os
import json
import tempfile
from werkzeug.utils import secure_filename
from utils.resume_parser import ResumeParser
from utils.skill_analyzer import SkillAnalyzer
from utils.ai_resume_generator import AIResumeGenerator
from datetime import datetime
import sqlite3
from io import BytesIO

# Try importing WeasyPrint for PDF generation
# Note: On Windows, WeasyPrint requires GTK+ runtime libraries which may not be installed
# If not available, the code will gracefully fall back to client-side PDF generation
HAS_WEASYPRINT = False
HTML = None
try:
    import warnings
    # Suppress WeasyPrint warnings during import
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        from weasyprint import HTML
        HAS_WEASYPRINT = True
        print("WeasyPrint loaded successfully - server-side PDF generation enabled")
except (ImportError, OSError, Exception) as e:
    # WeasyPrint not available - will fall back to client-side PDF generation
    # This is expected on Windows if GTK+ libraries are not installed
    HAS_WEASYPRINT = False
    HTML = None
    error_type = type(e).__name__
    print(f"WeasyPrint not available ({error_type}) - PDF download will use client-side generation. This is OK.")

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

app = Flask(__name__)
# Secret key for sessions (replace with env var in production)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-key')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['DATA_FOLDER'] = 'data'
app.config['DB_PATH'] = os.path.join(app.config['DATA_FOLDER'], 'app.db')

# Create required folders if they don't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['DATA_FOLDER'], exist_ok=True)

# File paths for simple JSON storage
USERS_FILE = os.path.join(app.config['DATA_FOLDER'], 'users.json')
ACTIVITY_FILE = os.path.join(app.config['DATA_FOLDER'], 'activity.json')


def _read_json(path, default):
    try:
        if not os.path.exists(path):
            return default
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def _write_json(path, data):
    tmp_path = path + '.tmp'
    with open(tmp_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def get_users():
    # Prefer DB if initialized
    try:
        conn = sqlite3.connect(app.config['DB_PATH'])
        conn.row_factory = sqlite3.Row
        cur = conn.execute('SELECT username, password, role, created_at FROM users')
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows
    except Exception:
        return _read_json(USERS_FILE, [])


def save_users(users):
    # Save to DB
    conn = sqlite3.connect(app.config['DB_PATH'])
    conn.execute('DELETE FROM users')
    for u in users:
        conn.execute('INSERT INTO users (username, password, role, created_at) VALUES (?, ?, ?, ?)',
                     (u.get('username'), u.get('password'), u.get('role'), u.get('created_at')))
    conn.commit()
    conn.close()


def add_activity(username, action, meta=None):
    ts = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    conn = sqlite3.connect(app.config['DB_PATH'])
    conn.execute('INSERT INTO activity (user, action, timestamp, ip, meta) VALUES (?, ?, ?, ?, ?)',
                 (username, action, ts, ip, json.dumps(meta or {})))
    conn.commit()
    conn.close()


def get_user_activities(username):
    conn = sqlite3.connect(app.config['DB_PATH'])
    conn.row_factory = sqlite3.Row
    cur = conn.execute('SELECT user, action, timestamp, ip, meta FROM activity WHERE user = ? ORDER BY id DESC', (username,))
    rows = []
    for r in cur.fetchall():
        rows.append({'user': r['user'], 'action': r['action'], 'timestamp': r['timestamp'], 'ip': r['ip'], 'meta': json.loads(r['meta'] or '{}')})
    conn.close()
    return rows


def init_db_and_migrate():
    # Create tables
    conn = sqlite3.connect(app.config['DB_PATH'])
    conn.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT, role TEXT, created_at TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS activity (id INTEGER PRIMARY KEY AUTOINCREMENT, user TEXT, action TEXT, timestamp TEXT, ip TEXT, meta TEXT)')
    conn.commit()
    # Migrate users.json
    try:
        cur = conn.execute('SELECT COUNT(1) FROM users')
        count = cur.fetchone()[0]
        if count == 0 and os.path.exists(USERS_FILE):
            users = _read_json(USERS_FILE, [])
            for u in users:
                conn.execute('INSERT OR IGNORE INTO users (username, password, role, created_at) VALUES (?, ?, ?, ?)',
                             (u.get('username'), u.get('password'), u.get('role'), u.get('created_at') or datetime.utcnow().isoformat()))
            conn.commit()
    except Exception:
        pass
    # Migrate activity.json
    try:
        cur = conn.execute('SELECT COUNT(1) FROM activity')
        count = cur.fetchone()[0]
        if count == 0 and os.path.exists(ACTIVITY_FILE):
            acts = _read_json(ACTIVITY_FILE, [])
            for a in acts:
                conn.execute('INSERT INTO activity (user, action, timestamp, ip, meta) VALUES (?, ?, ?, ?, ?)',
                             (a.get('user'), a.get('action'), a.get('timestamp'), a.get('ip'), json.dumps(a.get('meta') or {})))
            conn.commit()
    except Exception:
        pass
    conn.close()


def login_required(role=None):
    def decorator(fn):
        from functools import wraps
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not session.get('user'):
                return redirect(url_for('login'))
            user_role = session.get('user', {}).get('role')
            if role and user_role != role:
                # Redirect to appropriate dashboard if role mismatch
                if user_role == 'employee':
                    return redirect(url_for('user_dashboard'))
                elif user_role == 'company':
                    return redirect(url_for('company_dashboard'))
                elif user_role == 'admin':
                    return redirect(url_for('dashboard'))
                return redirect(url_for('index'))
            return fn(*args, **kwargs)
        return wrapper
    return decorator

# Initialize utility classes
resume_parser = ResumeParser()
skill_analyzer = SkillAnalyzer()
resume_generator = AIResumeGenerator()

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Home page."""
    return render_template('index.html')

@app.route('/login')
def login():
    """Login/Register page."""
    if session.get('user'):
        role = session['user'].get('role')
        if role == 'employee':
            return redirect(url_for('user_dashboard'))
        elif role == 'company':
            return redirect(url_for('company_dashboard'))
        elif role == 'admin':
            return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/user')
@login_required(role='employee')
def user_dashboard():
    """User dashboard for job seekers."""
    return render_template('user_dashboard.html')

@app.route('/company')
@login_required(role='company')
def company_dashboard():
    """Company dashboard for recruiters."""
    return render_template('company_dashboard.html')

@app.route('/dashboard')
@login_required(role='admin')
def dashboard():
    """Admin-only dashboard for viewing all user activities."""
    # Get all activities for admin
    conn = sqlite3.connect(app.config['DB_PATH'])
    conn.row_factory = sqlite3.Row
    cur = conn.execute('SELECT user, action, timestamp, ip, meta FROM activity ORDER BY id DESC LIMIT 100')
    rows = []
    for r in cur.fetchall():
        rows.append({
            'user': r['user'], 
            'action': r['action'], 
            'timestamp': r['timestamp'], 
            'ip': r['ip'], 
            'meta': json.loads(r['meta'] or '{}')
        })
    conn.close()
    activities = rows
    
    return render_template('activity_dashboard.html', activities=activities, is_admin=True)

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/auth/register', methods=['POST'])
def auth_register():
    data = request.get_json() or {}
    username = (data.get('username') or '').strip().lower()
    password = (data.get('password') or '').strip()
    role = (data.get('role') or '').strip()
    if not username or not password or role not in ['employee', 'company', 'admin']:
        return jsonify({'success': False, 'error': 'Invalid registration data'}), 400
    users = get_users()
    if any(u['username'] == username for u in users):
        return jsonify({'success': False, 'error': 'User already exists'}), 409
    users.append({
        'username': username,
        'password': password,  # NOTE: demo only; replace with hashed passwords in production
        'role': role,
        'created_at': datetime.utcnow().isoformat()
    })
    save_users(users)
    session['user'] = {'username': username, 'role': role}
    add_activity(username, 'Registered')
    return jsonify({'success': True})

@app.route('/auth/login', methods=['POST'])
def auth_login():
    data = request.get_json() or {}
    username = (data.get('username') or '').strip().lower()
    password = (data.get('password') or '').strip()
    remember = bool(data.get('remember'))
    users = get_users()
    user = next((u for u in users if u['username'] == username and u['password'] == password), None)
    if not user:
        return jsonify({'success': False, 'error': 'Invalid credentials'}), 401
    session['user'] = {'username': user['username'], 'role': user['role']}
    session.permanent = True if remember else False
    add_activity(username, 'Logged In')
    return jsonify({'success': True, 'role': user['role']})

@app.route('/api/activity', methods=['GET'])
def api_activity():
    if not session.get('user'):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    username = session['user']['username']
    return jsonify({'success': True, 'activities': get_user_activities(username)})

@app.route('/api/log_activity', methods=['POST'])
def api_log_activity():
    if not session.get('user'):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    data = request.get_json() or {}
    action = data.get('action') or 'Action'
    meta = data.get('meta') or {}
    add_activity(session['user']['username'], action, meta)
    return jsonify({'success': True})

@app.route('/api/analyze', methods=['POST'])
def analyze_resume():
    """Analyze uploaded resume."""
    try:
        if not session.get('user'):
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file uploaded'})
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'})
        
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': 'Invalid file type. Please upload PDF or DOCX files.'})
        
        # Get target role from form data
        target_role = request.form.get('target_role', 'software_engineer')
        
        # Save uploaded file temporarily
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        try:
            # Parse resume
            parse_result = resume_parser.parse_resume(file_path, target_role)
            
            if not parse_result['success']:
                return jsonify(parse_result)
            
            # Analyze skills for the target role
            analysis_result = skill_analyzer.analyze_resume_for_role(
                parse_result['text'], 
                target_role
            )
            
            if not analysis_result['success']:
                return jsonify(analysis_result)
            
            # Combine results
            # Include raw text so recruiter flow can forward it to ranking
            result = {
                'success': True,
                'contact_info': parse_result['contact_info'],
                'skills_analysis': parse_result['skills_analysis'],
                'role_analysis': analysis_result,
                'word_count': parse_result['word_count'],
                'text': parse_result['text']
            }
            
            add_activity(session['user']['username'], 'Analyzed Resume', {'target_role': target_role})
            return jsonify(result)
            
        finally:
            # Clean up uploaded file
            if os.path.exists(file_path):
                os.remove(file_path)
                
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/generate_resume', methods=['POST'])
def generate_resume():
    """Generate resume HTML from user data."""
    try:
        if not session.get('user'):
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        user_data = request.get_json()
        
        if not user_data:
            return jsonify({'success': False, 'error': 'No data provided'})
        
        # Generate resume HTML with template selection and links/projects
        resume_html = resume_generator.generate_resume_html(user_data)
        
        add_activity(session['user']['username'], 'Generated Resume', {'template': user_data.get('template'), 'target_role': user_data.get('target_role')})
        return jsonify({
            'success': True,
            'html': resume_html,
            'print': True  # hint to client to use print-based A4 export
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/download_pdf', methods=['POST'])
def download_pdf():
    """Generate and download PDF from HTML resume using WeasyPrint."""
    try:
        if not session.get('user'):
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'})
        
        # Support both HTML content directly or user_data for generation
        html_content = None
        if 'html' in data:
            html_content = data['html']
        elif 'user_data' in data:
            # Generate HTML from user_data if HTML not provided
            try:
                html_content = resume_generator.generate_resume_html(data['user_data'])
            except Exception as e:
                return jsonify({'success': False, 'error': f'Failed to generate HTML: {str(e)}'}), 500
        
        if not html_content:
            return jsonify({'success': False, 'error': 'No HTML content or user_data provided'}), 400
        
        filename = data.get('filename', 'AI_Resume.pdf')
        # Ensure filename ends with .pdf
        if not filename.endswith('.pdf'):
            filename += '.pdf'
        
        # Generate PDF using WeasyPrint
        if HAS_WEASYPRINT and HTML:
            try:
                # Create WeasyPrint HTML object from string
                html_doc = HTML(string=html_content)
                
                # Generate PDF with A4 page size
                # WeasyPrint respects @page CSS rules in the HTML
                pdf_bytes = html_doc.write_pdf()
                
                # Validate PDF was generated
                if not pdf_bytes or len(pdf_bytes) == 0:
                    raise ValueError("Generated PDF is empty")
                
                # Log activity
                add_activity(session['user']['username'], 'Downloaded PDF', {'filename': filename})
                
                # Return PDF as downloadable file
                return send_file(
                    BytesIO(pdf_bytes),
                    mimetype='application/pdf',
                    as_attachment=True,
                    download_name=filename
                )
            except Exception as e:
                # Log the error for debugging
                import traceback
                error_details = traceback.format_exc()
                print(f"WeasyPrint PDF generation error: {e}")
                print(f"Error details: {error_details}")
                # Fall back to client-side generation with 200 OK
                # This allows the frontend to gracefully handle the fallback
                return jsonify({
                    'success': True,
                    'html': html_content,
                    'filename': filename,
                    'use_client_side': True,
                    'message': 'Server-side PDF generation unavailable, using client-side generation'
                })
        else:
            # WeasyPrint not available - return HTML for client-side generation
            return jsonify({
                'success': True,
                'html': html_content,
                'filename': filename,
                'use_client_side': True,
                'message': 'Server-side PDF generation not available, using client-side generation'
            })
        
    except Exception as e:
        print(f"PDF download error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/rank', methods=['POST'])
def rank_resumes():
    """Rank multiple resumes against job keywords - simplified version."""
    try:
        if not session.get('user'):
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        data = request.get_json()
        
        if not data or 'resumes' not in data or 'job_keywords' not in data:
            return jsonify({'success': False, 'error': 'Missing required data'})
        
        resumes_data = data['resumes']
        job_keywords = data['job_keywords']
        
        if not resumes_data or not job_keywords:
            return jsonify({'success': False, 'error': 'Empty resumes or keywords'})
        
        # Simple ranking: extract text, analyze, rank
        ranked_resumes = []
        for idx, resume_data in enumerate(resumes_data):
            resume_text = resume_data.get('text', '')
            contact_info = resume_data.get('contact_info', {})
            
            # Calculate keyword match score
            text_lower = resume_text.lower()
            matched_keywords = []
            for keyword in job_keywords:
                if keyword.lower() in text_lower:
                    matched_keywords.append(keyword)
            
            keyword_score = (len(matched_keywords) / len(job_keywords) * 100) if job_keywords else 0
            
            # Extract skills
            skills = resume_data.get('skills_analysis', {}).get('found_skills', [])
            skill_count = len(skills)
            skill_diversity_score = min(skill_count / 20 * 100, 100)  # Max 20 skills = 100%
            
            # Calculate experience depth (word count as proxy)
            word_count = resume_data.get('word_count', len(resume_text.split()))
            experience_score = min(word_count / 500 * 100, 100)  # Max 500 words = 100%
            
            # Overall score (weighted)
            overall_score = (keyword_score * 0.5) + (skill_diversity_score * 0.3) + (experience_score * 0.2)
            
            # Find missing keywords
            missing_keywords = [kw for kw in job_keywords if kw.lower() not in text_lower]
            
            ranked_resumes.append({
                'contact_info': contact_info,
                'skills': skills,
                'keyword_score': round(keyword_score, 2),
                'skill_diversity_score': round(skill_diversity_score, 2),
                'experience_score': round(experience_score, 2),
                'overall_score': round(overall_score, 2),
                'matched_keywords': matched_keywords,
                'missing_keywords': missing_keywords,
                'skill_count': skill_count,
                'word_count': word_count,
                'source_index': idx,
                'text': resume_text
            })
        
        # Sort by overall score (descending)
        ranked_resumes.sort(key=lambda x: x['overall_score'], reverse=True)
        
        add_activity(session['user']['username'], 'Ranked Resumes', {'num_resumes': len(resumes_data)})
        return jsonify({
            'success': True,
            'ranked_resumes': ranked_resumes
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/roles', methods=['GET'])
def get_roles():
    """Get available job roles."""
    try:
        roles = skill_analyzer.get_available_roles()
        return jsonify({'success': True, 'roles': roles})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/role/<role_name>', methods=['GET'])
def get_role_requirements(role_name):
    """Get requirements for a specific role."""
    try:
        requirements = skill_analyzer.get_role_requirements(role_name)
        if not requirements:
            return jsonify({'success': False, 'error': f'Role "{role_name}" not found'})
        
        return jsonify({'success': True, 'requirements': requirements})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/analyze_text', methods=['POST'])
def analyze_text():
    """Analyze manually entered text."""
    try:
        if not session.get('user'):
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        data = request.get_json()
        
        if not data or 'text' not in data or 'target_role' not in data:
            return jsonify({'success': False, 'error': 'Missing text or target role'})
        
        text = data['text']
        target_role = data['target_role']
        
        # Analyze skills for the target role
        analysis_result = skill_analyzer.analyze_resume_for_role(text, target_role)
        
        add_activity(session['user']['username'], 'Analyzed Text', {'target_role': target_role})
        return jsonify(analysis_result)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.errorhandler(413)
def too_large(e):
    return jsonify({'success': False, 'error': 'File too large. Maximum size is 16MB.'}), 413

@app.errorhandler(404)
def not_found(e):
    return render_template('index.html'), 404

@app.errorhandler(500)
def internal_error(e):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Create uploads directory
    os.makedirs('uploads', exist_ok=True)
    # Init DB and migrate
    init_db_and_migrate()
    
    # Run the app
    app.run(debug=True, host='0.0.0.0', port=5000)
