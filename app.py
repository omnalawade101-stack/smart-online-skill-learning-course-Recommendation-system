from functools import wraps
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
app = Flask(__name__)
app.secret_key = 'supersecretkey'
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'username' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            course_id TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS quiz (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_id INTEGER,
        question TEXT,
        option1 TEXT,
        option2 TEXT,
        option3 TEXT,
        option4 TEXT,
        correct_option INTEGER
    )
    ''')
    conn.commit()
    conn.close()
@app.route('/')
def home():
    username = session.get('username')
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM courses")
        courses = cursor.fetchall()
        if not courses:
            raise Exception("No courses")
    except:
        courses = [
            (1, 'Python Programming', 'Python', 'Master Python from scratch', 'FREE', '', '', 'https://via.placeholder.com/300x180'),
            (2, 'Web Development', 'Web Dev', 'Learn HTML, CSS & JS', 'FREE', '', '', 'https://via.placeholder.com/300x180'),
            (3, 'Data Science Intro', 'Data Science', 'Data Analysis with Python', 'FREE', '', '', 'https://via.placeholder.com/300x180')
        ]
    finally:
        conn.close()

    return render_template('index.html', username=username, courses=courses)

    

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')

        try:
            conn = sqlite3.connect('database.db')
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)", (username, email, password))
            conn.commit()
            conn.close()
            return redirect('/login')
        except Exception as e:
            print("Database Error:", e)
            flash('Email already exists or Database Error!')
            return redirect('/register')

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ? AND password = ?", (email, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session['username'] = user[1]
            return redirect('/')
        else:
            flash('Invalid Credentials!')
            return redirect('/login')

    return render_template('login.html')
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/enroll', methods=['POST'])
def enroll():
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Pehle Login Karein!'}), 401
    
    data = request.get_json()
    course_id = data.get('course_id')
    username = session.get('username')
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'status': 'error', 'message': 'User nahi mila!'}), 404
        
    user_id = user[0]
    
    cursor.execute("SELECT * FROM enrollments WHERE user_id = ? AND course_id = ?", (user_id, course_id))
    already_enrolled = cursor.fetchone()
    
    if already_enrolled:
        conn.close()
        return jsonify({'status': 'warning', 'message': 'Aap pehle se is course me enrolled hain!'})
    
    cursor.execute("INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)", (user_id, course_id))
    conn.commit()
    conn.close()
    
    return jsonify({'status': 'success', 'message': 'Course Successful Enroll Ho Gaya!'})
@app.route('/my-courses')
def my_courses():
    if 'username' not in session:
        return redirect('/login')
        
    username = session.get('username')
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT courses.* FROM courses 
        JOIN enrollments ON courses.id = enrollments.course_id 
        JOIN users ON users.id = enrollments.user_id 
        WHERE users.username = ?
    ''', (username,))
    
    user_courses = cursor.fetchall()
    conn.close()
    
    return render_template('my_courses.html', courses=user_courses)
@app.route('/player/<int:course_id>')
def player(course_id):
    if 'username' not in session:
        return redirect('/login')
        
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM courses WHERE id = ?', (course_id,))
    course = cursor.fetchone()
    conn.close()
    
    if course:
        return render_template('player.html', course=course)
    return "Course nahi mila!", 404
@app.route('/complete-course/<int:course_id>', methods=['POST'])
def complete_course(course_id):
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Unauthorized'}), 401
    
    return jsonify({'status': 'success', 'message': 'Course marked as completed!'})
@app.route('/certificate/<int:course_id>')
def certificate(course_id):
    if 'username' not in session:
        return redirect('/login')
    
    username = session.get('username')
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM courses WHERE id = ?', (course_id,))
    course = cursor.fetchone()
    conn.close()
    
    return render_template('certificate.html', username=username, course=course)    
@app.route('/add_course', methods=['GET', 'POST'])
def add_course():
    if request.method == 'POST':
        skill = request.form['skill']
        course_name = request.form['course_name']
        description = request.form.get('description', '')
        video_url = request.form.get('video_url', '')

        if 'watch?v=' in video_url:
            video_url = video_url.replace('watch?v=', 'embed/')
        elif 'youtu.be/' in video_url:
            video_url = video_url.replace('youtu.be/', 'www.youtube.com/embed/')

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute('INSERT INTO courses (title, category, description, video_url) VALUES (?, ?, ?, ?)', 
                       (course_name, skill, description, video_url))
        conn.commit()
        conn.close()

        return redirect('/')
    return render_template('add_course.html')
@app.route('/quiz')
@app.route('/quiz/<int:course_id>')
def show_quiz(course_id=1):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    # Table agar pehle se nahi hai toh auto-create ho jayega
    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_scores 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, score INTEGER, status TEXT)''')
    conn.commit()
    conn.close()
    return render_template('quiz.html', course_id=course_id)

@app.route('/save_score', methods=['POST'])
def save_score():
    data = request.get_json()
    user_score = data.get('score', 0)
    status = 'PASS' if user_score >= 10 else 'FAIL'
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO quiz_scores (score, status) VALUES (?, ?)', (user_score, status))
    conn.commit()
    conn.close()
    
    return jsonify({"status": "success", "score": user_score})
@app.route('/dashboard')
@login_required
def dashboard():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # All records fetch karein
    cursor.execute('SELECT id, score, status FROM quiz_scores ORDER BY id DESC')
    scores = cursor.fetchall()
    
    # Analytics calculate karein
    cursor.execute('SELECT COUNT(*), MAX(score) FROM quiz_scores')
    total_attempts, max_score = cursor.fetchone()
    
    cursor.execute("SELECT COUNT(*) FROM quiz_scores WHERE status = 'PASS'")
    pass_count = cursor.fetchone()[0]
    
    fail_count = (total_attempts or 0) - (pass_count or 0)
    conn.close()
    
    return render_template('dashboard.html', 
                           scores=scores, 
                           total=total_attempts or 0, 
                           passed=pass_count or 0, 
                           failed=fail_count or 0, 
                           highest=max_score or 0)
@app.route('/certificate/<int:cert_id>')
def certificate_page(cert_id):
    # Session se logged-in user ka naam le rahe hain, default Name fallback ke saath
    student_name = session.get('username', 'Om Anil Nalawade')
    return render_template('certificate.html', cert_id=cert_id, username=student_name)
@app.route('/verify/<int:cert_id>')
def verify_certificate(cert_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, score, status FROM quiz_scores WHERE id = ?', (cert_id,))
    record = cursor.fetchone()
    conn.close()
    return render_template('verify.html', record=record)

    if record:
        return f"""
        <div style='text-align:center; font-family:Arial; margin-top:50px;'>
            <h2 style='color:green;'>✔️ Valid Certificate</h2>
            <p>Certificate ID: #{record[0]}</p>
            <p>Score: {record[1]} / 20</p>
            <p>Status: <strong>{record[2]}</strong></p>
        </div>
        """
    else:
        return "<h2 style='color:red; text-align:center; margin-top:50px;'>❌ Invalid Certificate ID</h2>"    
if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0',port=5000,debug=True)
