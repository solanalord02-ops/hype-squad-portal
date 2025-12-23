from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'hype_squad_super_secret_key_2025'  # Change this in production!
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Model
class Applicant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    telegram_number = db.Column(db.String(50), nullable=False)
    twitter_handle = db.Column(db.String(100))
    quiz_score = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Declined
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)

# Create database if not exists
with app.app_context():
    db.create_all()

# Hardcoded admin (for simplicity – change password later!)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "hypesquad2025"  # CHANGE THIS BEFORE GOING LIVE

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/apply', methods=['GET', 'POST'])
def apply():
    if request.method == 'POST':
        username = request.form['username']
        telegram = request.form['telegram']
        twitter = request.form.get('twitter', '')

        # Basic validation
        if not username or not telegram:
            flash('Username and Telegram number are required!', 'danger')
            return redirect(url_for('apply'))

        # Check if already applied
        if Applicant.query.filter_by(telegram_number=telegram).first():
            flash('You have already applied!', 'warning')
            return redirect(url_for('apply'))

        # Create new applicant (quiz later)
        new_applicant = Applicant(
            username=username,
            telegram_number=telegram,
            twitter_handle=twitter,
            quiz_score=0,
            status='Pending'
        )
        db.session.add(new_applicant)
        db.session.commit()

        # Store applicant ID in session for quiz
        session['applicant_id'] = new_applicant.id
        flash('Application submitted! Now complete the quick test.', 'success')
        return redirect(url_for('quiz'))

    return render_template('apply.html')

@app.route('/quiz', methods=['GET', 'POST'])
def quiz():
    if 'applicant_id' not in session:
        flash('Please apply first!', 'danger')
        return redirect(url_for('apply'))

    applicant = Applicant.query.get(session['applicant_id'])

    if request.method == 'POST':
        answers = {
            'q1': request.form.get('q1'),
            'q2': request.form.get('q2'),
            'q3': request.form.get('q3'),
            'q4': request.form.get('q4'),
            'q5': request.form.get('q5')
        }

        # Correct answers
        correct = {'q1': 'b', 'q2': 'c', 'q3': 'a', 'q4': 'b', 'q5': 'c'}
        score = sum(1 for k, v in answers.items() if v == correct.get(k))

        applicant.quiz_score = score * 20  # 20 points per question
        db.session.commit()

        session.pop('applicant_id', None)
        flash(f'Quiz completed! Score: {applicant.quiz_score}% – Application under review.', 'success')
        return redirect(url_for('dashboard', applicant_id=applicant.id))

    return render_template('quiz.html')

@app.route('/dashboard/<int:applicant_id>')
def dashboard(applicant_id):
    applicant = Applicant.query.get_or_404(applicant_id)
    return render_template('dashboard.html', applicant=applicant)

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            flash('Welcome back, Boss!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials', 'danger')
    return render_template('admin_login.html')

@app.route('/login', methods=['GET', 'POST'])
@app.route('/dashboard_login', methods=['GET', 'POST'])
def dashboard_login():
    if request.method == 'POST':
        telegram = request.form['telegram']
        applicant = Applicant.query.filter_by(telegram_number=telegram).first()
        if applicant:
            flash(f'Welcome back, {applicant.username}! Status: {applicant.status}', 'success')
            return redirect(url_for('dashboard', applicant_id=applicant.id))
        else:
            flash('No application found with this Telegram number. Apply first!', 'danger')
            return redirect(url_for('apply'))
    
    return render_template('dashboard_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        flash('Admin access required', 'danger')
        return redirect(url_for('admin_login'))

    applicants = Applicant.query.order_by(Applicant.applied_at.desc()).all()
    return render_template('admin_dashboard.html', applicants=applicants)

@app.route('/admin/approve/<int:applicant_id>')
def approve(applicant_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    applicant = Applicant.query.get_or_404(applicant_id)
    applicant.status = 'Approved'
    db.session.commit()
    flash(f'{applicant.username} approved!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/decline/<int:applicant_id>')
def decline(applicant_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    applicant = Applicant.query.get_or_404(applicant_id)
    applicant.status = 'Declined'
    db.session.commit()
    flash(f'{applicant.username} declined.', 'warning')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('Logged out', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)