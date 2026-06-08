from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from datetime import datetime
from werkzeug.security import check_password_hash, generate_password_hash
from flask import Flask, send_file, request
import pandas as pd
import io
import csv
from flask import make_response
from io import StringIO
import pytz
from reportlab.pdfgen import canvas
import sqlite3
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet



app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Required for session handling



# ---------------- HOME PAGE ---------------- #
@app.route('/')
def index():
    return render_template('index.html')

#-----------------REGISTER------------------#
def get_db_connection():
    conn= sqlite3.connect('dbsams1.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        student_no = request.form.get('student_no', '').strip()
        name = request.form.get('Name', '').strip()
        lastname = request.form.get('LastName', '').strip()
        password = request.form['password']
        course = request.form.get('Course', '').strip()
        section = request.form.get('Section', '').strip()
        yr_lvl = request.form.get('yr_lvl', '').strip()
        access = "Student"

        if len(password) < 8:
            flash("Password must be at least 8 characters long.", "error")
            return redirect(url_for('register'))
        
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if student number already exists
        cursor.execute('SELECT COUNT(*) FROM registration WHERE student_no = ?', (student_no,))
        if cursor.fetchone()[0] > 0:
            flash("Student Number already exists! Please use a different one.", "error")
            conn.close()
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)
        
        # Insert user data
        cursor.execute('''
            INSERT INTO registration (student_no, Name, LastName, Password, Course, Section, yr_lvl, access)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (student_no, name, lastname, hashed_password, course, section, yr_lvl, access))

        conn.commit()
        conn.close()

        flash("You are now registered successfully!", "success")
        return redirect(url_for('register'))

    return render_template('register.html')
#-------------------END OF REGISTRATION-----------------------------#

# ----------------Route to search students by section------------------#
@app.route('/search_by_section', methods=['GET'])
def search_by_section():
    section = request.args.get('section')

    students = []
    if section:
        conn = sqlite3.connect('dbsams1.db')
        c = conn.cursor()
        c.execute("SELECT student_number, name, department, section FROM students WHERE section = ?", (section,))
        students = c.fetchall()
        conn.close()

    return render_template('search_section.html', students=students)  
# ----------------END of Route to search students by section------------------#

# ---------------- LOGIN FOR STUDENT ---------------- #
@app.route('/home', methods=['POST'])
def home():
    access = request.form['access']
    username = request.form['student_no']
    password = request.form['Password']
    auth_key = request.form.get('auth_key')

    conn = sqlite3.connect('dbsams1.db')
    cursor = conn.cursor()

    if access == "Student":
        cursor.execute('SELECT password, approval_status FROM registration WHERE student_no = ? AND access = ?',
                       (username, 'Student'))
        row = cursor.fetchone()
        conn.close()

        if row:
            stored_password, approval_status = row
            if approval_status != "Approved":
                flash('Your account has not been approved. Please contact the admin.')
                return redirect(url_for('index'))

            if check_password_hash(stored_password, password):
                session['student_no'] = username
                return redirect(url_for('home_student'))
            else:
                flash('Invalid student credentials')
                return redirect(url_for('index'))
        else:
            flash('Invalid student credentials')
            return redirect(url_for('index'))

    elif access == "Admin":
        correct_auth_key = "URSAUTH2025"

        if auth_key != correct_auth_key:
            conn.close()
            flash('Invalid admin authentication key')
            return redirect(url_for('index'))

        cursor.execute('SELECT password FROM registration WHERE student_no = ? AND access = ?',
                       (username, 'Admin'))
        row = cursor.fetchone()
        conn.close()
        if row and check_password_hash(row[0], password):
            session['access'] = 'Admin'
            return redirect(url_for('home_admin'))
        else:
            flash('Invalid admin credentials')
            return redirect(url_for('index'))

    else:
        conn.close()
        flash('Please select user type')
        return redirect(url_for('index'))

#------------------END OF LOGIN STUDENT--------------------#

#------------------ADMIN APPROVAL OF STUDENTS ACC-----------------#
@app.route('/approve_students')
def approve_students():
    if session.get('access') != 'Admin':
        flash('Access denied.')
        return redirect(url_for('index'))

    conn = sqlite3.connect('dbsams1.db')
    cursor = conn.cursor()

    # Pending students
    cursor.execute('SELECT student_no, Name, LastName FROM registration WHERE approval_status = "Pending" AND access = "Student" ORDER BY student_no')
    pending_students = cursor.fetchall()

    # Approved students
    cursor.execute('SELECT student_no, Name, LastName FROM registration WHERE approval_status = "Approved" AND access = "Student" ORDER BY student_no')
    approved_students = cursor.fetchall()
    
    # Rejected students (if you want to display them)
    cursor.execute('SELECT student_no, Name, LastName FROM registration WHERE approval_status = "Rejected" AND access = "Student" ORDER BY student_no')
    rejected_students = cursor.fetchall()

    conn.close()

    return render_template('approve_students.html', 
                         pending_students=pending_students, 
                         approved_students=approved_students,
                         rejected_students=rejected_students)

@app.route('/approve_student/<student_no>')
def approve_student(student_no):
    if session.get('access') != 'Admin':
        flash('Access denied.')
        return redirect(url_for('index'))

    conn = sqlite3.connect('dbsams1.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE registration SET approval_status = "Approved" WHERE student_no = ? AND access = "Student"', (student_no,))
    conn.commit()
    conn.close()

    flash('Student approved successfully.')
    return redirect(url_for('approve_students'))

@app.route('/reject_student/<student_no>')
def reject_student(student_no):
    if session.get('access') != 'Admin':
        flash('Access denied.')
        return redirect(url_for('index'))

    conn = sqlite3.connect('dbsams1.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE registration SET approval_status = "Rejected" WHERE student_no = ? AND access = "Student"', (student_no,))
    conn.commit()
    conn.close()

    flash('Student rejected successfully.')
    return redirect(url_for('approve_students'))

#---------------------END OF ADMIN APPROVAL OF STUDENTS ACC-----------------------#

#-----------------ADMIN HOME---------------------#
@app.route('/home/admin')
def home_admin():
    access = session.get('access')
    if not access:
        flash("Please log in first.")
        return redirect(url_for('index'))
    return render_template('home_admin.html')

@app.route('/attendance_admin')
def attendance_admin():
    conn = sqlite3.connect('dbsams1.db')
    cursor = conn.cursor()
    cursor.execute("""
        SELECT student_no, Name, LastName, yr_lvl, Section 
        FROM registration
        WHERE access != 'Admin' AND approval_status != 'Pending'
        """)
    rows = cursor.fetchall()
    students = [
        {
            'student_no': row[0],
            'Name': row[1],
            'LastName': row[2],
            'yr_lvl': row[3],
            'Section': row[4],
        }
        for row in rows
    ]
    conn.close()
    return render_template('attendance_admin_table.html', students=students, is_attendance_page=True)

@app.route('/home/admin/attendance profile')
def attendance_profile():
    access = session.get('access')
    if not access:
        flash("Please log in first.")
        return redirect(url_for('index'))
    
    # Get student ID from session
    student_id = session.get('student_id')
    
    # Connect to database
    conn = get_db_connection()
    
    # Get student information
    student = conn.execute('SELECT * FROM students WHERE student_no = ?', (student_id,)).fetchone()
    
    # Get current date
    current_date = datetime.now()
    year = current_date.year
    month = current_date.month
    
    # Get attendance data for current month
    attendance_records = conn.execute(
        '''SELECT * FROM attendance 
           WHERE student_id = ? 
           AND strftime('%Y', date) = ? 
           AND strftime('%m', date) = ?''',
        (student_id, str(year), str(month).zfill(2))
    ).fetchall()
    
    # Process attendance data
    attendance_data = {}
    present_count = 0
    absent_count = 0
    late_count = 0
    
    for record in attendance_records:
        date_str = record['date']  # Assuming date is stored as YYYY-MM-DD
        status = record['status'].lower()
        attendance_data[date_str] = status
        
        if status == 'present':
            present_count += 1
        elif status == 'absent':
            absent_count += 1
        elif status == 'late':
            late_count += 1
    
    # Calculate attendance rate
    total_days = present_count + absent_count + late_count
    attendance_rate = round((present_count / total_days) * 100) if total_days > 0 else 0
    
    conn.close()
    
    return render_template(
        'attendance_student.html',
        student=student,
        attendance_data=attendance_data,
        stats={
            'present_count': present_count,
            'absent_count': absent_count,
            'late_count': late_count
        },
        attendance_rate=attendance_rate
    )
    
@app.route('/home/admin/assessment')
def admin_assessment():
    conn = sqlite3.connect('dbsams1.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    try:
        # Fetch all assessments ordered by type and title
        cursor.execute('SELECT * FROM assessments ORDER BY type, title')
        assessments = cursor.fetchall()

        return render_template('Assessment_admin.html', assessments=assessments)

    except Exception as e:
        flash("Error fetching assessments: " + str(e), "error")
        return redirect(url_for('home_admin'))

    finally:
        conn.close()


#------------------END OF ADMIN HOME---------------------------#

#--------GRADE RESULT-------#
@app.route('/home/admin/grade result')
def admin_grade():
    access = session.get('access')
    if not access or access != 'Admin':
        flash("Please log in with admin privileges.")
        return redirect(url_for('index'))
    
    conn = sqlite3.connect('dbsams1.db')
    cursor = conn.cursor()
    cursor.execute("""
        SELECT student_no, Name, LastName, yr_lvl, Section 
        FROM registration
        WHERE access != 'Admin' AND approval_status != 'Pending'
        """)
    rows = cursor.fetchall()
    students = [
        {
            'student_no': row[0],
            'full_name': f"{row[1]} {row[2]}",
            'year_section': f"{row[3]}-{row[4]}"
        }
        for row in rows
    ]
    conn.close()
    
    return render_template('Grade_admin.html', students=students)
    
@app.route('/get-all-grades')
def get_all_grades():
    try:
        conn = get_db_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM grade_records
            ORDER BY student_name
        ''')
        
        records = cursor.fetchall()
        conn.close()
        
        result = []
        for record in records:
            result.append(dict(record))
        
        return jsonify(result)
        
    except Exception as e:
        print(f"Error getting all grades: {str(e)}")
        return jsonify([]), 500

@app.route('/get-grades/<student_id>')
def get_grades(student_id):
    try:
        conn = get_db_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get student data from grade_records
        cursor.execute('''
            SELECT * FROM grade_records 
            WHERE student_no = ?
        ''', (student_id,))
        
        record = cursor.fetchone()
        conn.close()
        
        if not record:
            return jsonify({
                'success': False,
                'message': 'Student not found'
            }), 404
        
        # Process the data and structure it for the frontend
        result = {
            'prelim': {
                'quiz1': None,
                'quiz2': None,
                'quiz3': None,
                'exam': None,
                'grade': None
            },
            'midterm': {
                'quiz1': None,
                'quiz2': None,
                'quiz3': None,
                'exam': None,
                'grade': None
            },
            'final': {
                'quiz1': None,
                'quiz2': None,
                'quiz3': None,
                'exam': None,
                'grade': None
            }
        }
        
        # Fill in data from the database record
        terms = ['prelim', 'midterm', 'final']
        assessments = ['quiz1', 'quiz2', 'quiz3', 'exam']
        
        for term in terms:
            # Get the overall grade for the term
            if record[term] is not None:
                result[term]['grade'] = float(record[term])
            
            # Get individual assessment data
            for assessment in assessments:
                score_field = f"{term}_{assessment}_score"
                total_field = f"{term}_{assessment}_total"
                equivalent_field = f"{term}_{assessment}_equivalent"
                
                if score_field in record and record[score_field] is not None:
                    result[term][assessment] = {
                        'score': float(record[score_field]),
                        'total': float(record[total_field]) if record[total_field] is not None else 0,
                        'equivalent': float(record[equivalent_field]) if record[equivalent_field] is not None else 0
                    }
        
        return jsonify(result)
        
    except Exception as e:
        print(f"Error getting grades: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
        
# Add export to csv functionality in grade result @app.route('/export_csv')@app.route('/export_csv')
def export_csv():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT student_no, student_name, prelim, midterm, final, equivalent_grade, remarks 
            FROM grade_records
            ORDER BY student_name
        ''')
        
        records = cursor.fetchall()
        conn.close()
        
        # Convert to pandas DataFrame
        df = pd.DataFrame([dict(record) for record in records])
        
        # Create a buffer
        buffer = io.StringIO()
        df.to_csv(buffer, index=False)
        buffer.seek(0)
        
        return send_file(
            io.BytesIO(buffer.getvalue().encode()),
            mimetype='text/csv',
            as_attachment=True,
            download_name='grade_records.csv'
        )
        
    except Exception as e:
        print(f"Error exporting to CSV: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/export_pdf')
def export_pdf():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT student_no, student_name, prelim, midterm, final, equivalent_grade, remarks 
            FROM grade_records
            ORDER BY student_name
        ''')
        
        records = cursor.fetchall()
        conn.close()
        
        # Create a buffer for the PDF
        buffer = io.BytesIO()
        
        # Create the PDF document
        doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
        elements = []
        
        # Add a title
        styles = getSampleStyleSheet()
        elements.append(Paragraph("Grade Records", styles['Title']))
        
        # Create table data
        data = [['Student ID', 'Student Name', 'Prelim', 'Midterm', 'Final', 'Equivalent Grade', 'Remarks']]
        
        for record in records:
            record_dict = dict(record)
            row = [
                record_dict['student_no'],
                record_dict['student_name'],
                str(record_dict['prelim']) if record_dict['prelim'] is not None else '-',
                str(record_dict['midterm']) if record_dict['midterm'] is not None else '-',
                str(record_dict['final']) if record_dict['final'] is not None else '-',
                f"{float(record_dict['equivalent_grade']):.2f}" if record_dict['equivalent_grade'] is not None else '-',
                record_dict['remarks'] if record_dict['remarks'] is not None else '-'
            ]
            data.append(row)
        
        # Create the table
        table = Table(data)
        
        # Add style to the table
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ])
        table.setStyle(style)
        
        # Add the table to the elements
        elements.append(table)
        
        # Build the PDF
        doc.build(elements)
        
        # Reset buffer position
        buffer.seek(0)
        
        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name='grade_records.pdf'
        )
        
    except Exception as e:
        print(f"Error exporting to PDF: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
        
        
@app.route('/add-quiz-exam-info-column')
def add_quiz_exam_info_column():
    if 'access' not in session or session['access'] != 'Admin':
        return 'Not authorized', 403

    try:
        conn = sqlite3.connect('dbsams1.db')
        cursor = conn.cursor()

        # Check if the column already exists
        cursor.execute("PRAGMA table_info(grade_records)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'quiz_exam_info' not in columns:
            cursor.execute("ALTER TABLE grade_records ADD COLUMN quiz_exam_info TEXT")
            conn.commit()
            return '✅ Column quiz_exam_info added successfully!'
        else:
            return 'ℹ️ Column quiz_exam_info already exists.'
        
    except Exception as e:
        return f'❌ Error: {str(e)}'
    finally:
        conn.close()
#--------------------END OF GRADE RESULT----------------#

#-----------------ADMIN ASSESSMENT------------#
@app.route('/create-assessment', methods=['GET', 'POST'])
def create_quiz():
    assessment_id = request.args.get('assessment_id')

    if not assessment_id:
        return "Missing assessment_id in URL", 400

    with sqlite3.connect('dbsams1.db', timeout=10) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT title FROM assessments WHERE id = ?', (assessment_id,))
        row = cursor.fetchone()

        if not row:
            return "Assessment not found.", 404

        assessment_title = row[0]

    cursor.execute('''
        SELECT question_id, question, type, choice1, choice2, choice3, choice4, correct_answer
        FROM question_bank WHERE assessment_id = ?
    ''', (assessment_id,))
    rows = cursor.fetchall()

    questions = [
        {
            'question_id': row[0],
            'question': row[1],
            'type': row[2],
            'choice1': row[3],
            'choice2': row[4],
            'choice3': row[5],
            'choice4': row[6],
            'correct_answer': row[7]
        }
        for row in rows
    ]

    if request.method == 'POST':
        action = request.form.get('action')  # Determine whether it's an add, edit, or remove action

        if action == 'add':
            question_texts = request.form.getlist('question_text[]')
            question_types = request.form.getlist('question_type[]')
            correct_answers = request.form.getlist('correct_answer[]')

            if len(question_texts) == len(question_types) == len(correct_answers):
                with sqlite3.connect('dbsams1.db', timeout=10) as conn:
                    cursor = conn.cursor()

                    for i in range(len(question_texts)):
                        q_type = question_types[i]
                        q_text = question_texts[i]
                        correct = correct_answers[i]

                        if q_type == 'mcq':
                            choice1 = request.form.getlist('choice1[]')[i]
                            choice2 = request.form.getlist('choice2[]')[i]
                            choice3 = request.form.getlist('choice3[]')[i]
                            choice4 = request.form.getlist('choice4[]')[i]
                        else:
                            choice1 = choice2 = choice3 = choice4 = None

                        cursor.execute('''
                            INSERT INTO question_bank (
                                question, choice1, choice2, choice3, choice4, correct_answer, type, assessment_id
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (q_text, choice1, choice2, choice3, choice4, correct, q_type, assessment_id))

                    conn.commit()

                flash('Questions added to assessment successfully!', 'success')
                return redirect(url_for('create_quiz', assessment_id=assessment_id))

            flash('Mismatch in the number of questions and answers.', 'error')

        elif action == 'remove':
            question_id = request.form.get('question_id')
            if question_id:
                with sqlite3.connect('dbsams1.db', timeout=10) as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        DELETE FROM question_bank WHERE question_id = ?
                    ''', (question_id,))
                    conn.commit()

                flash('Question removed successfully!', 'success')
                return redirect(url_for('create_quiz', assessment_id=assessment_id))

        elif action == 'edit':
            question_id = request.form.get('question_id')
            question_text = request.form.get('question_text')
            question_type = request.form.get('question_type')
            correct_answer = request.form.get('correct_answer')

            if question_id:
                with sqlite3.connect('dbsams1.db', timeout=10) as conn:
                    cursor = conn.cursor()

                    if question_type == 'mcq':
                        choice1 = request.form.get('choice1')
                        choice2 = request.form.get('choice2')
                        choice3 = request.form.get('choice3')
                        choice4 = request.form.get('choice4')
                    else:
                        choice1 = choice2 = choice3 = choice4 = None

                    cursor.execute('''
                        UPDATE question_bank
                        SET question = ?, type = ?, choice1 = ?, choice2 = ?, choice3 = ?, choice4 = ?, correct_answer = ?
                        WHERE question_id = ?
                    ''', (question_text, question_type, choice1, choice2, choice3, choice4, correct_answer, question_id))

                    conn.commit()

                flash('Question updated successfully!', 'success')
                return redirect(url_for('create_quiz', assessment_id=assessment_id))

    return render_template('create_quiz.html', assessment_title=assessment_title, questions=questions, assessment_id=assessment_id)



#-----------------------------END OF ADMIN ASSESSMENT--------------------------#

# ---------------- STUDENT HOME ---------------- #
@app.route('/home_student')
def home_student():
    if 'student_no' not in session:
        return redirect(url_for('index'))

    student_no = session['student_no']
    conn = sqlite3.connect('dbsams1.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get student info
    cursor.execute('SELECT Name, LastName, student_no, Course, Section, yr_lvl FROM registration WHERE student_no = ?', (student_no,))
    student = cursor.fetchone()

    # Fetch upcoming assessments
    cursor.execute('''
        SELECT * FROM assessments 
        WHERE status = "Upcoming" 
        ORDER BY type, available_until
    ''')
    upcoming_assessments = cursor.fetchall()

    # Fetch available (published) assessments
    cursor.execute('''
        SELECT * FROM assessments 
        WHERE status = "Published" 
        ORDER BY type, available_until
    ''')
    available_assessments = cursor.fetchall()

    # Fetch completed assessments
    cursor.execute('''
        SELECT a.*, s.submitted_at, s.score, s.total
        FROM assessments a
        JOIN assessment_scores s ON a.id = s.assessment_id
        WHERE s.student_no = ? AND a.status = "Closed"
        ORDER BY s.submitted_at DESC
    ''', (student_no,))
    completed_assessments = cursor.fetchall()

    conn.close()

    return render_template(
        'home_student.html',
        student=student,
        upcoming_assessments=upcoming_assessments,
        available_assessments=available_assessments,
        completed_assessments=completed_assessments
    )

@app.route('/attendance')
def attendance():
    if 'student_no' not in session:
        return redirect(url_for('index'))
    
    # Get student info from database
    student_no = session.get('student_no')
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT student_no, Name, LastName, Course, Section, yr_lvl FROM registration WHERE student_no = ?', 
                  (student_no,))
    student = cursor.fetchone()
    
    # Get current month's attendance records
    current_month = datetime.now().month
    
    cursor.execute('''
        SELECT attendance_date, status, remarks 
        FROM attendance 
        WHERE student_id = ? AND strftime('%m', attendance_date) = ?
        ORDER BY attendance_date
    ''', (student_no, f"{current_month:02d}"))
    
    attendance_records = cursor.fetchall()
    
    # Get attendance statistics
    cursor.execute('''
        SELECT 
            COUNT(CASE WHEN status = 'present' THEN 1 END) as present_count,
            COUNT(CASE WHEN status = 'absent' THEN 1 END) as absent_count,
            COUNT(CASE WHEN status = 'late' THEN 1 END) as late_count,
            COUNT(*) as total_count
        FROM attendance 
        WHERE student_id = ? AND strftime('%m', attendance_date) = ?
    ''', (student_no, f"{current_month:02d}"))
    
    stats = cursor.fetchone()
    conn.close()
    
    # Calculate attendance rate
    attendance_rate = 0
    if stats['total_count'] > 0:
        attendance_rate = round((stats['present_count'] / stats['total_count']) * 100) 
    
    # Convert to dict for JSON serialization in JavaScript
    attendance_data = {}
    for record in attendance_records:
        attendance_data[record['attendance_date']] = record['status']
    
    return render_template('attendance_student.html', 
                           student=student, 
                           attendance_data=attendance_data,
                           stats=stats,
                           attendance_rate=attendance_rate)

@app.route('/get_all_attendance_records', methods=['GET'])
def get_all_attendance_records():
    if 'access' not in session and 'student_no' not in session:
        return jsonify({'success': False, 'message': 'Please log in first.'})
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get all attendance records with student information
    cursor.execute('''
        SELECT a.student_id, r.Name || ' ' || r.LastName as student_name, 
               r.Section, r.yr_lvl as year_level, a.attendance_date, 
               a.status, a.remarks
        FROM attendance a
        JOIN registration r ON a.student_id = r.student_no
        ORDER BY a.attendance_date DESC, r.Section, r.student_no
    ''')
    
    records = cursor.fetchall()
    conn.close()
    
    return jsonify({
        'success': True,
        'records': [dict(r) for r in records]
    })
#-----------------END OF STUDENT HOME-----------------#

#-------------REcord Grades-------------#
@app.route('/admin_grade_results')
def admin_grade_results():
    # Admin route to view all grade records
    conn = get_db_connection()
    grade_records = conn.execute('SELECT * FROM grade_records').fetchall()
    conn.close()
    return render_template('admin_grade_results.html', grade_records=grade_records)

@app.route('/quiz')
def quiz():
    if 'student_no' not in session:
        return redirect(url_for('index'))
    return render_template('quiz_student.html')

@app.route('/exam')
def exam():
    if 'student_no' not in session:
        return redirect(url_for('index'))
    return render_template('exam_student.html')

@app.route('/save-overall-final-grade', methods=['POST'])
def save_overall_final_grade():
    try:
        data = request.json
        student_id = data.get('student_id')  # Fetch student_id
        final_grade = data.get('final_grade')  # Correctly fetch final_grade

        # Ensure both student_id and final_grade are present
        if not student_id or final_grade is None:
            return jsonify({'success': False, 'message': 'Missing student_id or final_grade.'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Use a parameterized query to prevent SQL injection
        cursor.execute('UPDATE grade_records SET final = ? WHERE student_no = ?', (final_grade, student_id))
        conn.commit()
        conn.close()

        return jsonify({'success': True})

    except Exception as e:
        # Log the error here, if you can, for debugging purposes
        print(f"Error occurred while saving final grade: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500
    
@app.route('/save-grade', methods=['POST'])
def save_grade():
    try:
        data = request.get_json()
        student_id = data.get('student_id')
        term = data.get('term')  # 'prelim', 'midterm', or 'final'
        assessment = data.get('assessment')  # 'quiz1', 'quiz2', 'quiz3', or 'exam'
        score = float(data.get('score', 0))
        total_score = float(data.get('total_score', 0))

        # Calculate equivalent grade
        def calculate_equivalent(score, total):
            if total <= 0: return 5.0
            percentage = (score / total) * 100
            if percentage >= 96.5: return 1.0
            if percentage >= 93.5: return 1.25
            if percentage >= 90.5: return 1.5
            if percentage >= 87.5: return 1.75
            if percentage >= 84.5: return 2.0
            if percentage >= 81.5: return 2.25
            if percentage >= 78.5: return 2.5
            if percentage >= 75.5: return 2.75
            if percentage >= 72.5: return 3.0
            if percentage >= 69.5: return 3.5
            if percentage >= 66.5: return 4.0
            if percentage >= 60.0: return 4.5
            return 5.0

        equivalent = calculate_equivalent(score, total_score)
        remarks = "Passed" if equivalent <= 3.0 else "Failed"

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if student exists, if not create record
        cursor.execute("SELECT 1 FROM grade_records WHERE student_no = ?", (student_id,))
        if not cursor.fetchone():
            # Get student name from registration if available
            cursor.execute("SELECT Name, LastName FROM registration WHERE student_no = ?", (student_id,))
            student_data = cursor.fetchone()
            student_name = f"{student_data['Name']} {student_data['LastName']}" if student_data else "Unknown Student"
            
            cursor.execute(
                "INSERT INTO grade_records (student_no, student_name) VALUES (?, ?)",
                (student_id, student_name)
            )

        # Update the specific assessment fields
        cursor.execute(f"""
            UPDATE grade_records 
            SET 
                {term}_{assessment}_score = ?,
                {term}_{assessment}_total = ?,
                {term}_{assessment}_equivalent = ?,
                {term}_{assessment}_remarks = ?
            WHERE student_no = ?
        """, (score, total_score, equivalent, remarks, student_id))

        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'equivalent': equivalent,
            'remarks': remarks
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e),
            'error_type': type(e).__name__
        }), 500

@app.route('/get_student_report/<student_id>')
def get_student_report(student_id):
    # Fetch overall grades report for a student
    conn = get_db_connection()
    student_info = conn.execute('SELECT * FROM registration WHERE student_no = ?', (student_id,)).fetchone()
    grades = conn.execute('SELECT * FROM grade_records WHERE student_no = ?', (student_id,)).fetchone()
    conn.close()

    if student_info and grades:
        student_report = {
            'name': f"{student_info['Name']} {student_info['LastName']}",
            'course': student_info['Course'],
            'section': student_info['Section'],
            'yr_lvl': student_info['yr_lvl'],
            'prelim': grades['prelim'],
            'midterm': grades['midterm'],
            'final': grades['final'],
            'remarks': grades['remarks'] if grades['remarks'] else "N/A"
        }
        return jsonify(student_report)
    else:
        return jsonify({'error': "Student not found or no grades available."}), 404

@app.route('/delete-grade', methods=['DELETE'])
def delete_grade():
    try:
        data = request.json
        student_id = data.get('student_id')
        term = data.get('term')
        assessment = data.get('assessment')

        if not student_id or not term or not assessment:
            return jsonify({'success': False, 'message': 'Missing required data'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Update the specific field to NULL for both score and total score
        update_query = f'UPDATE grade_records SET {term}_{assessment} = NULL, {term}_{assessment}_total = NULL WHERE student_no = ?'
        cursor.execute(update_query, (student_id,))
        
        conn.commit()
        conn.close()

        return jsonify({'success': True})
    except Exception as e:
        print(f"Error in delete_grade: {str(e)}")
        return jsonify({'success': False, 'message': str(e)})

@app.route('/save-overall-prelim-grade', methods=['POST'])
def save_overall_prelim_grade():
    data = request.json
    student_id = data.get('student_id')
    prelim_grade = data.get('prelim_grade')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE grade_records SET prelim = ? WHERE student_no = ?', (prelim_grade, student_id))
    conn.commit()
    conn.close()

    return jsonify({'success': True})

@app.route('/save-overall-midterm-grade', methods=['POST'])
def save_overall_midterm_grade():
    data = request.json
    student_id = data.get('student_id')
    midterm_grade = data.get('midterm_grade')

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE grade_records SET midterm = ? WHERE student_no = ?', (midterm_grade, student_id))
    conn.commit()
    conn.close()

    return jsonify({'success': True})

@app.route('/add-to-grade-records', methods=['POST'])
def add_to_grade_records():
    try:
        data = request.get_json()
        student_id = data.get('student_id')
        
        # Check which grades are provided
        prelim_grade = data.get('prelim_grade')
        midterm_grade = data.get('midterm_grade')
        final_grade = data.get('final_grade')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if student exists in grade_records
        cursor.execute("SELECT 1 FROM grade_records WHERE student_no = ?", (student_id,))
        exists = cursor.fetchone()
        
        if not exists:
            # Get student name from registration if available
            cursor.execute("SELECT Name, LastName FROM registration WHERE student_no = ?", (student_id,))
            student_data = cursor.fetchone()
            student_name = f"{student_data['Name']} {student_data['LastName']}" if student_data else "Unknown Student"
            
            # Create new record
            cursor.execute(
                "INSERT INTO grade_records (student_no, student_name) VALUES (?, ?)",
                (student_id, student_name)
            )
        
        # Update query parts based on what grades are provided
        updates = []
        params = []
        
        if prelim_grade is not None:
            updates.append("prelim = ?")
            params.append(prelim_grade)
            
        if midterm_grade is not None:
            updates.append("midterm = ?")
            params.append(midterm_grade)
            
        if final_grade is not None:
            updates.append("final = ?")
            params.append(final_grade)
        
        # Calculate equivalent grade if we have all three grades
        if prelim_grade is not None and midterm_grade is not None and final_grade is not None:
            # Calculate final equivalent (assuming 30/30/40 weights)
            equivalent = (float(prelim_grade) * 0.3 + float(midterm_grade) * 0.3 + float(final_grade) * 0.4)
            remarks = "Passed" if equivalent <= 3.0 else "Failed"
            
            updates.append("equivalent_grade = ?")
            params.append(equivalent)
            updates.append("remarks = ?")
            params.append(remarks)
        
        # Add student_id to params
        params.append(student_id)
        
        # Execute update if we have fields to update
        if updates:
            update_query = f"UPDATE grade_records SET {', '.join(updates)} WHERE student_no = ?"
            cursor.execute(update_query, params)
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
        
    except Exception as e:
        print(f"Error in add_to_grade_records: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

def safe_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
    
@app.route('/grade result')
def grade():
    if 'student_no' not in session:
        return redirect(url_for('index'))
    
    student_no = session['student_no']
    
    conn = sqlite3.connect('dbsams1.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Get student info
    cursor.execute('SELECT Name, LastName, Course, Section, yr_lvl FROM registration WHERE student_no = ?', (student_no,))
    student_info = cursor.fetchone()
    
    if student_info:
        student_name = student_info['Name'] + ' ' + student_info['LastName']
        year_section = student_info['yr_lvl'] + ' - ' + student_info['Section']
        course = student_info['Course']
    else:
        student_name = "Unknown"
        year_section = "Unknown"
        course = "Unknown"
    
    # Grade record
    cursor.execute('SELECT prelim, midterm, final, remarks FROM grade_records WHERE student_no = ?', (student_no,))
    grade_record = cursor.fetchone()
    
    # Published assessments
    cursor.execute('''
        SELECT title, subject, type, status, available_until
        FROM assessments
        WHERE status = 'Published'
    ''')
    published_assessments = cursor.fetchall()
    
    # Closed assessment scores for student
    cursor.execute('''
        SELECT ascores.score, ascores.total AS total_items, ascores.submitted_at AS date,
               a.title, a.subject, a.type
        FROM assessment_scores AS ascores
        JOIN assessments AS a ON ascores.assessment_id = a.id
        WHERE ascores.student_no = ? AND a.status = 'Closed'
    ''', (student_no,))
    quiz_data = cursor.fetchall()
    
    # Unsubmitted closed assessments
    cursor.execute('''
        SELECT a.title, a.subject, a.type, a.status, a.available_until
        FROM assessments AS a
        LEFT JOIN assessment_scores AS ascores 
            ON a.id = ascores.assessment_id AND ascores.student_no = ?
        WHERE ascores.assessment_id IS NULL AND a.status = 'Closed'
    ''', (student_no,))
    unsubmitted_data = cursor.fetchall()
    
    # Process quiz scores
    quiz_scores = []
    for quiz in quiz_data:
        score = safe_float(quiz['score'])
        total = safe_float(quiz['total_items'])
        percentage = (score / total) * 100 if total > 0 else 0
        
        status = "Passed" if percentage >= 75 else "Failed"
        
        quiz_scores.append({
            'title': quiz['title'],
            'subject': quiz['subject'],
            'type': quiz['type'],
            'date': quiz['date'],
            'score': score,
            'total': total,
            'final_grade': "%.1f%%" % percentage,
            'status': status
        })
    
    quiz_average = sum(safe_float(q['score']) for q in quiz_scores) / len(quiz_scores) if quiz_scores else 0
    
    # GPA calculation
    total_score = 0
    count = 0
    if grade_record:
        for key in ['prelim', 'midterm', 'final']:
            val = grade_record[key]
            if val is not None and str(val).strip() != '-' and str(val).strip() != '':
                total_score += safe_float(val)
                count += 1
    gpa = round(total_score / count, 2) if count > 0 else 0
    
    # Remarks
    overall_remarks = "Passed" if gpa <= 3.0 else "Failed"
    if overall_remarks == 'Passed':
        if gpa <= 1.25:
            remark = "Excellent performance. Keep up the good work!"
        elif gpa <= 2.0:
            remark = "Very good performance. Keep it up!"
        else:
            remark = "Good performance. Continue to work hard."
    else:
        remark = "Needs improvement. Please consult with your instructor."
    
    conn.close()
    
    return render_template(
        'grade_result.html',
        student_name=student_name,
        student_id=student_no,
        year_section=year_section,
        course=course,
        quiz_scores=quiz_scores,
        exam_scores=[],  # placeholder if not yet implemented
        quiz_average=round(quiz_average, 1),
        gpa=gpa,
        remarks=remark,
        prelim=grade_record['prelim'] if grade_record else '-',
        midterm=grade_record['midterm'] if grade_record else '-',
        final=grade_record['final'] if grade_record else '-',
        overall_status=overall_remarks,
        unsubmitted_quizzes=unsubmitted_data,
        published_assessments=published_assessments
    )


@app.route('/export-grades')
def export_grades():
    if 'student_no' not in session:
        return redirect(url_for('index'))
    
    student_no = session['student_no']
    conn = sqlite3.connect('dbsams1.db')
    cursor = conn.cursor()
    
    # First, fetch student information from registration table
    cursor.execute('''
        SELECT Name, LastName, student_no, course, section 
        FROM registration 
        WHERE student_no = ?
    ''', (student_no,))
    student_info = cursor.fetchone()
    
    # Fetch quiz scores where status is 'Closed'
    cursor.execute('''
        SELECT qs.score, qs.total, qs.timestamp, a.title, a.subject, a.type
        FROM quiz_scores AS qs
        JOIN assessments AS a ON qs.quiz_id = a.quiz_id
        JOIN quizzes AS q ON q.assessment_id = a.id
        WHERE qs.student_no = ? AND q.status = 'Closed'
    ''', (student_no,))
    results = cursor.fetchall()
    conn.close()

    # Create CSV
    si = StringIO()
    writer = csv.writer(si)
    
    # Add student information at the top of the CSV
    writer.writerow(['Name', f"{student_info[0]} {student_info[1]}"])
    writer.writerow(['Student ID', student_info[2]])
    writer.writerow(['Course', student_info[3]])
    writer.writerow(['Year & Section', student_info[4]])
    writer.writerow([]) # Empty row as separator
    
    # Add the assessment results
    writer.writerow(['Assessment', 'Subject', 'Type', 'Score', 'Total', 'Date'])

    for row in results:
        writer.writerow([row[3], row[4], row[5], row[0], row[1], row[2]])

    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=grade_results.csv"
    output.headers["Content-type"] = "text/csv"
    return output
    
@app.route('/delete-student-grade', methods=['DELETE'])
def delete_student_grade():
    data = request.json
    student_id = data.get('student_id')

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM grade_records WHERE student_no = ?', (student_id,))
    conn.commit()
    conn.close()

    return jsonify({'success': True})
    
@app.route('/download_grade_pdf')
def download_grade_pdf():
    if 'student_no' not in session:
        return redirect(url_for('index'))

    student_no = session['student_no']
    conn = sqlite3.connect('dbsams1.db')
    cursor = conn.cursor()

    # Get student info
    cursor.execute('SELECT Name, LastName, Section, yr_lvl, Course FROM registration WHERE student_no = ?', (student_no,))
    student = cursor.fetchone()
    full_name = f"{student[0]} {student[1]}"

    # Get exam and quiz results
    cursor.execute('SELECT type, subject, date, score, total, final_grade, status FROM exam_scores WHERE student_no = ?', (student_no,))
    exams = cursor.fetchall()
    cursor.execute('SELECT number, topic, date, score, total, final_grade, status FROM quiz_scores WHERE student_no = ?', (student_no,))
    quizzes = cursor.fetchall()
    conn.close()

    # Create DataFrame
    data = []
    for e in exams:
        data.append(['Exam: ' + e[0], e[1], e[2], e[3], e[4], e[5], e[6]])
    for q in quizzes:
        data.append(['Quiz ' + str(q[0]), q[1], q[2], q[3], q[4], q[5], q[6]])

    df = pd.DataFrame(data, columns=['Type', 'Subject', 'Date', 'Score', 'Total', 'Final Grade', 'Status'])

    # Create PDF
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle("Grade Report")
    pdf.setFont("Helvetica", 12)

    y = 750
    pdf.drawString(30, y, f"Student Name: {full_name}")
    pdf.drawString(30, y - 15, f"ID: {student_no} | Section: {student[2]} | Year Level: {student[3]} | Course: {student[4]}")
    y -= 40

    for index, row in df.iterrows():
        if y < 60:
            pdf.showPage()
            pdf.setFont("Helvetica", 12)
            y = 750
        pdf.drawString(30, y, f"{row['Type']} | {row['Subject']} | {row['Date']} | Score: {row['Score']}/{row['Total']} | Grade: {row['Final Grade']} | {row['Status']}")
        y -= 20

    pdf.save()
    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name='grade_report.pdf', mimetype='application/pdf')

@app.route('/download_grade_csv')
def download_grade_csv():
    if 'student_no' not in session:
        return redirect(url_for('index'))

    student_no = session['student_no']
    conn = sqlite3.connect('dbsams1.db')
    cursor = conn.cursor()

    # Get exam and quiz results
    cursor.execute('SELECT type, subject, date, score, total, final_grade, status FROM exam_scores WHERE student_no = ?', (student_no,))
    exams = cursor.fetchall()
    cursor.execute('SELECT number, topic, date, score, total, final_grade, status FROM quiz_scores WHERE student_no = ?', (student_no,))
    quizzes = cursor.fetchall()
    conn.close()

    # Build DataFrame
    data = []
    for e in exams:
        data.append(['Exam: ' + e[0], e[1], e[2], e[3], e[4], e[5], e[6]])
    for q in quizzes:
        data.append(['Quiz ' + str(q[0]), q[1], q[2], q[3], q[4], q[5], q[6]])

    df = pd.DataFrame(data, columns=['Type', 'Subject', 'Date', 'Score', 'Total', 'Final Grade', 'Status'])

    # Convert to CSV
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)

    return send_file(
        io.BytesIO(buffer.getvalue().encode()),
        mimetype='text/csv',
        download_name='grade_report.csv',
        as_attachment=True
    )
#----------------------END OF GRADE RESULT------------------#

#--------------------ASSESSMENT--------------------#
@app.route('/assessment')
def assessment():
    if 'student_no' not in session:
        return redirect(url_for('index'))

    student_no = session.get('student_no')

    conn = sqlite3.connect('dbsams1.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get student info
    cursor.execute('SELECT Name, LastName, student_no, Section, yr_lvl FROM registration WHERE student_no = ?', (student_no,))
    student = cursor.fetchone()

    # Fetch assessments from the assessments table
    cursor.execute('SELECT * FROM assessments WHERE status = "Upcoming"')
    upcoming_assessments = cursor.fetchall()

    cursor.execute('SELECT * FROM assessments WHERE status = "Published"')
    available_assessments = cursor.fetchall()

    # Fetch completed assessments and join with assessment_scores to get completion date
    cursor.execute('''
        SELECT a.*, s.submitted_at
        FROM assessments a
        JOIN assessment_scores s ON a.id = s.assessment_id
        WHERE a.status = "Closed" AND s.student_no = ?
    ''', (student_no,))
    completed_assessments = cursor.fetchall()

    conn.close()

    return render_template(
        'assessment_student.html',
        student=student,
        upcoming_assessments=upcoming_assessments,
        available_assessments=available_assessments,
        completed_assessments=completed_assessments
    )

@app.route('/take-quiz/<int:assessment_id>', methods=['GET', 'POST'])
def take_quiz(assessment_id):
    if 'student_no' not in session:
        return redirect(url_for('index'))

    student_no = session['student_no']
    conn = sqlite3.connect('dbsams1.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get assessment details from the 'assessments' table
    cursor.execute('SELECT * FROM assessments WHERE id = ?', (assessment_id,))
    assessment = cursor.fetchone()
    if not assessment:
        flash("Assessment not found", "error")
        return redirect(url_for('assessment'))

    # Check if student has already submitted this assessment
    cursor.execute('''
        SELECT is_submitted FROM assessment_scores
        WHERE assessment_id = ? AND student_no = ?
    ''', (assessment_id, student_no))
    record = cursor.fetchone()
    has_submitted = record and record['is_submitted'] == 1

    # Fetch all questions tied to this assessment from the 'question_bank' table
    cursor.execute('''
        SELECT question_id, question, choice1, choice2, choice3, choice4, correct_answer, type
        FROM question_bank
        WHERE assessment_id = ?
    ''', (assessment_id,))
    questions = cursor.fetchall()

    conn.close()

    # Prepare quiz data to pass to the template
    quiz_data = {
        'id': assessment['id'],  # Use the 'id' from the 'assessments' table
        'title': assessment['title'],  # Use 'title' from 'assessments'
        'subject': assessment['subject'],  # Use 'subject' from 'assessments'
        'type': assessment['type'],  # Use 'type' from 'assessments'
    }

    return render_template(
        'take_quiz.html',
        quiz=quiz_data,
        questions=questions,
        has_submitted=has_submitted
    )


#----------------END OF VIEW ASSESSMENT----------------#


#-----------------SUBMIT QUIZ------------------------#
from datetime import datetime
import pytz

local_tz = pytz.timezone('Asia/Manila')

@app.route('/submit-quiz', methods=['POST'])
def submit_quiz():
    if 'student_no' not in session:
        return redirect(url_for('index'))

    answers = {}
    for question in request.form:
        if question.startswith('question_'):
            try:
                question_id = int(question.split('_')[1])
                answers[question_id] = request.form[question]  # Store the choice (choice1, choice2, etc.)
            except (ValueError, IndexError):
                continue

    student_no = session['student_no']
    conn = sqlite3.connect('dbsams1.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get the assessment_id from the first question
    first_qid = next(iter(answers), None)
    if not first_qid:
        flash("No answers submitted.", "error")
        return redirect(url_for('assessment'))

    cursor.execute('SELECT assessment_id FROM question_bank WHERE question_id = ?', (first_qid,))
    row = cursor.fetchone()
    if not row:
        flash("Assessment not found.", "error")
        return redirect(url_for('assessment'))

    assessment_id = row['assessment_id']

    # Check for existing submission
    cursor.execute('''
        SELECT is_submitted FROM assessment_scores
        WHERE assessment_id = ? AND student_no = ?
    ''', (assessment_id, student_no))
    submission = cursor.fetchone()
    if submission and submission['is_submitted'] == 1:
        flash("You have already submitted this quiz.", "error")
        return redirect(url_for('assessment'))

    # Fetch all questions for this assessment
    cursor.execute('''
        SELECT question_id, type, correct_answer, choice1, choice2, choice3, choice4
        FROM question_bank
        WHERE assessment_id = ?
    ''', (assessment_id,))
    questions = cursor.fetchall()

    score = 0
    total_questions = len(questions)

    for q in questions:
        qid = q['question_id']
        qtype = q['type']
        correct_key = q['correct_answer']  # This should be 'choice1', 'choice2', etc.
        student_ans = answers.get(qid)

        if qtype == 'mcq':
            actual_correct = q[correct_key] if correct_key in q.keys() else None
            if student_ans and actual_correct and student_ans.strip() == correct_key.strip():
                score += 1  # Increment score for correct MCQ

        elif qtype == 'short':
            # Manual checking expected for short answer
            if student_ans and student_ans.strip():
                pass  # Optionally, you can check and mark as correct for certain short answers

    # Save score
    utc_now = datetime.utcnow().replace(tzinfo=pytz.utc)
    local_now = utc_now.astimezone(local_tz)

    cursor.execute('''
        INSERT INTO assessment_scores (assessment_id, student_no, score, total, is_submitted, submitted_at)
        VALUES (?, ?, ?, ?, 1, ?)
    ''', (assessment_id, student_no, score, total_questions, local_now.strftime('%Y-%m-%d %H:%M:%S')))

    # Save individual answers
    for qid, ans in answers.items():
        cursor.execute('''
            INSERT INTO student_answers (assessment_id, student_no, question_id, answer)
            VALUES (?, ?, ?, ?)
        ''', (assessment_id, student_no, qid, ans))

    conn.commit()
    conn.close()

    flash("You have submitted the quiz.")
    return redirect(url_for('assessment'))



#-------------------END OF SUBMIT QUIZ--------------------#

#------------------VIEW SUBMISSION-------------------------#
@app.route("/view_submissions/<int:assessment_id>")
def view_submissions(assessment_id):
    conn = sqlite3.connect("dbsams1.db")
    conn.row_factory = sqlite3.Row  # This ensures we get dictionary-like rows
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            r.Name,
            r.LastName,
            r.student_no,
            COALESCE(assessment_scores.score, '-') AS score,
            COALESCE(assessment_scores.total, '-') AS total,
            COALESCE(assessment_scores.submitted_at, '-') AS timestamp,
            CASE 
                WHEN assessment_scores.is_submitted = 1 THEN 'Yes'
                ELSE 'No'
            END AS is_submitted,
            COALESCE(GROUP_CONCAT(student_answers.answer, '; '), '-') AS student_answers
        FROM registration r
        LEFT JOIN assessment_scores 
            ON r.student_no = assessment_scores.student_no 
            AND assessment_scores.assessment_id = ?
        LEFT JOIN student_answers 
            ON r.student_no = student_answers.student_no 
            AND student_answers.assessment_id = ?
        WHERE r.access != 'Admin' AND r.approval_status != 'Pending'
        GROUP BY r.student_no
        ORDER BY r.student_no
    """, (assessment_id, assessment_id))

    submissions = cursor.fetchall()
    conn.close()

    # Construct a dictionary for answers
    submissions_dict = []
    for submission in submissions:
        answers = submission['student_answers'].split('; ') if submission['student_answers'] != '-' else []
        # Convert to a dictionary, assuming you want qid => answer mapping
        answers_dict = {str(i + 1): ans for i, ans in enumerate(answers)} if answers else {}
        submission_dict = dict(submission)
        submission_dict['answers_dict'] = answers_dict
        submissions_dict.append(submission_dict)

    return render_template("view_submissions.html", submissions=submissions_dict, assessment_id=assessment_id)


@app.route("/view_answer/<int:assessment_id>/<student_no>", methods=['GET', 'POST'])
def view_answer(assessment_id, student_no):
    conn = sqlite3.connect("dbsams1.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if request.method == 'POST':
        question_id = request.form.get("question_id")
        result = request.form.get("result")

        # Update manual_status in student_answers table
        cursor.execute("""
            UPDATE student_answers
            SET manual_status = ?
            WHERE assessment_id = ? AND student_no = ? AND question_id = ?
        """, (result, assessment_id, student_no, question_id))
        conn.commit()

        # Recalculate score after updating manual_status
        recalculate_score(assessment_id, student_no, cursor)
        conn.commit()

        return redirect(url_for("view_answer", assessment_id=assessment_id, student_no=student_no))

    # Fetch answers
    cursor.execute("""
        SELECT 
            qb.question, 
            qb.choice1, 
            qb.choice2, 
            qb.choice3, 
            qb.choice4,
            sa.answer,
            qb.type,
            sa.manual_status,
            sa.question_id 
        FROM student_answers sa
        JOIN question_bank qb 
            ON sa.question_id = qb.question_id 
            AND sa.assessment_id = qb.assessment_id
        WHERE sa.assessment_id = ? AND sa.student_no = ?
    """, (assessment_id, student_no))

    answers = cursor.fetchall()
    conn.close()

    answers_dict = []
    for answer in answers:
        choices = {
            "choice1": answer["choice1"],
            "choice2": answer["choice2"],
            "choice3": answer["choice3"],
            "choice4": answer["choice4"],
        }
        answers_dict.append({
            "question": answer["question"],
            "answer": answer["answer"],
            "type": answer["type"],
            "choices": choices,
            "manual_status": answer["manual_status"],
            "question_id": answer["question_id"],
        })

    return render_template("view_answer.html", answers=answers_dict, student_no=student_no, assessment_id=assessment_id)

def recalculate_score(assessment_id, student_no, cursor):
    # Count correct MCQ answers
    cursor.execute("""
        SELECT COUNT(*)
        FROM student_answers sa
        JOIN question_bank qb 
            ON sa.question_id = qb.question_id AND sa.assessment_id = qb.assessment_id
        WHERE sa.assessment_id = ? 
            AND sa.student_no = ?
            AND qb.type = 'mcq'
            AND sa.answer = qb.correct_answer
    """, (assessment_id, student_no))
    mcq_correct = cursor.fetchone()[0]

    # Count correct short answers marked manually
    cursor.execute("""
        SELECT COUNT(*)
        FROM student_answers sa
        JOIN question_bank qb 
            ON sa.question_id = qb.question_id AND sa.assessment_id = qb.assessment_id
        WHERE sa.assessment_id = ?
            AND sa.student_no = ?
            AND qb.type = 'short'
            AND sa.manual_status = 'correct'
    """, (assessment_id, student_no))
    short_correct = cursor.fetchone()[0]

    total_score = mcq_correct + short_correct

    # Count total number of questions
    cursor.execute("""
        SELECT COUNT(*)
        FROM question_bank
        WHERE assessment_id = ?
    """, (assessment_id,))
    total_questions = cursor.fetchone()[0]

    # Update or insert into assessment_scores
    cursor.execute("""
        SELECT 1 FROM assessment_scores
        WHERE assessment_id = ? AND student_no = ?
    """, (assessment_id, student_no))
    exists = cursor.fetchone()

    if exists:
        cursor.execute("""
            UPDATE assessment_scores
            SET score = ?, total = ?
            WHERE assessment_id = ? AND student_no = ?
        """, (total_score, total_questions, assessment_id, student_no))
    else:
        cursor.execute("""
            INSERT INTO assessment_scores (assessment_id, student_no, score, total, is_submitted)
            VALUES (?, ?, ?, ?, 1)
        """, (assessment_id, student_no, total_score, total_questions))




#------------------------END OF VIEW SUBMISSIONS----------------------#

#-----------------------UPDATE ASSESSMENTS-------------------------#
@app.route('/update_status', methods=['POST'])
def update_status():
    assessment_id = request.form.get('assessment_id')
    status = request.form.get('status')

    if not assessment_id or not status:
        flash('Error: Missing assessment ID or status.', 'error')
        return redirect(url_for('admin_assessment'))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('UPDATE assessments SET status = ? WHERE id = ?', (status, assessment_id))
    conn.commit()
    conn.close()

    flash('Assessment status updated successfully.', 'success')
    return redirect(url_for('admin_assessment'))



#----------------------END OF UPDATE ASSESSMENTS--------------------#

#-------------------------REVIEW ASSESSMENT FOR STUDENT---------------#
@app.route("/review_assessment/<int:assessment_id>")
def review_assessment(assessment_id):
    conn = sqlite3.connect("dbsams1.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT assessment_name, description, status, available_until, type, subject
        FROM assessment_bank
        WHERE assessment_id = ?
    """, (assessment_id,))
    assessment_info = cursor.fetchone()

    if not assessment_info:
        flash("Assessment not found.", "error")
        return redirect(url_for("assessment"))

    # Step 2: Check session for student_no
    student_no = session.get("student_no")
    if student_no:
        student_no = student_no.strip()

    if not student_no:
        flash("You must be logged in to review an assessment.", "error")
        return redirect(url_for("login"))

    cursor.execute("""
        SELECT score, total, is_submitted, submitted_at
        FROM assessment_scores
        WHERE assessment_id = ? AND student_no = ?
    """, (assessment_id, student_no))
    student_result = cursor.fetchone()

    if not student_result:
        flash("You have not taken this assessment or there is no record of your submission.", "error")
        return redirect(url_for("assessment"))

    # Check if submitted
    score, total, is_submitted, submitted_at = student_result
    if is_submitted == 0:
        flash("You have not submitted the assessment yet.", "warning")
        return redirect(url_for("assessment"))

    conn.close()

    return render_template("review_assessment.html", assessment_info=assessment_info, student_result=student_result)


#---------------------END OF REVIEW ASSESSMENT FOR STUDENTS-------------------------#



# ---------------- LOGOUT ---------------- #
@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect(url_for('index'))
# ---------------- END OF LOGOUT ---------------- #

# ---------------- ATTENDANCE MANAGEMENT FOR ADMIN ---------------- #

@app.route('/record_attendance', methods=['POST'])
def record_attendance():
    if 'access' not in session:
        flash("Please log in first.")
        return redirect(url_for('index'))

    student_id = request.form.get('student_id')
    attendance_date = request.form.get('attendance_date')
    attendance_time = request.form.get('attendance_time', '')
    status = request.form.get('status')
    remarks = request.form.get('remarks', '')

    # Combine date and time into a single datetime string
    datetime_str = f"{attendance_date} {attendance_time}"

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Begin the transaction
        cursor.execute('BEGIN IMMEDIATE')
        
        # Check if the student exists
        cursor.execute('SELECT COUNT(*) FROM registration WHERE student_no = ? AND approval_status != "Pending"', (student_id,))
        if cursor.fetchone()[0] == 0:
            flash("Student number does not exist!", "error")
            return redirect(url_for('attendance_admin'))

        # Check if there's already a record for this student on this date
        cursor.execute('''
            SELECT COUNT(*) FROM attendance 
            WHERE student_id = ? AND DATE(substr(attendance_date, 1, 10)) = DATE(?)
        ''', (student_id, attendance_date))
        
        has_record = cursor.fetchone()[0]
        
        if has_record:
            # Update existing record
            cursor.execute('''
                UPDATE attendance 
                SET attendance_date = ?, status = ?, remarks = ?
                WHERE student_id = ? AND DATE(substr(attendance_date, 1, 10)) = DATE(?)
            ''', (datetime_str, status, remarks, student_id, attendance_date))
            flash("Attendance record updated successfully!", "success")
        else:
            # Insert new record
            cursor.execute('''
                INSERT INTO attendance (student_id, attendance_date, status, remarks)
                VALUES (?, ?, ?, ?)
            ''', (student_id, datetime_str, status, remarks))
            flash("Attendance recorded successfully!", "success")

        conn.commit()
    except sqlite3.Error as e:
        conn.rollback()  # Rollback in case of error
        flash(f"An error occurred: {str(e)}", "error")
    finally:
        conn.close()  # Ensure the database connection is closed

    return redirect(url_for('attendance_admin'))

@app.route('/view_attendance', methods=['GET'])
def view_attendance():
    if 'access' not in session and 'student_no' not in session:
        flash("Please log in first.")
        return redirect(url_for('index'))
    
    view_type = request.args.get('view_type')
    
    # Fixed month handling
    month = request.args.get('month')
    if month is None:
        month = datetime.now().month - 1  # Current month (0-indexed for JS)
    else:
        month = int(month)  # This is 0-indexed (0=Jan, 1=Feb...)
    
    # Convert from JavaScript 0-indexed to 1-indexed month for SQL
    sql_month = month + 1
    if sql_month < 1 or sql_month > 12:
        sql_month = datetime.now().month
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if view_type == 'individual':
        student_id = request.args.get('student_id')
        
        # Get student info
        cursor.execute('''
            SELECT r.student_no, r.Name, r.LastName, r.Course, r.Section, r.yr_lvl, r.approval_status
            FROM registration r 
            WHERE r.student_no = ? AND r.approval_status != 'Pending'
        ''', (student_id,))
        student = cursor.fetchone()
        
        if not student:
            flash("Student not found!", "error")
            conn.close()
            return redirect(url_for('attendance_admin'))
        
        # Retrieve attendance records for the selected month - modified to extract time
        # and to correctly filter by month
        cursor.execute('''
            SELECT 
                substr(attendance_date, 1, 10) as attendance_date,
                CASE 
                    WHEN length(attendance_date) > 10 
                    THEN substr(attendance_date, 12)
                    ELSE NULL
                END as attendance_time,
                status, 
                remarks 
            FROM attendance 
            WHERE student_id = ? AND strftime('%m', substr(attendance_date, 1, 10)) = ? 
            ORDER BY attendance_date
        ''', (student_id, "{:02d}".format(sql_month)))
        
        attendance_records = cursor.fetchall()
        
        # Get attendance statistics - also updated to use the proper month filter
        cursor.execute('''
            SELECT 
                COUNT(CASE WHEN status = 'present' THEN 1 END) as present_count,
                COUNT(CASE WHEN status = 'absent' THEN 1 END) as absent_count,
                COUNT(CASE WHEN status = 'late' THEN 1 END) as late_count,
                COUNT(*) as total_count
            FROM attendance 
            WHERE student_id = ? AND strftime('%m', substr(attendance_date, 1, 10)) = ? 
        ''', (student_id, "{:02d}".format(sql_month)))
        
        stats = cursor.fetchone()

        conn.close()

        attendance_rate = round((stats['present_count'] / stats['total_count']) * 100) if stats['total_count'] > 0 else 0
        
        return jsonify({
            'success': True,
            'viewType': 'individual',
            'student': dict(student),
            'records': [dict(r) for r in attendance_records],
            'stats': {
                'present': stats['present_count'],
                'absent': stats['absent_count'],
                'late': stats['late_count'],
                'attendanceRate': attendance_rate
            },
            'month': month  # Keep the 0-indexed month for JavaScript
        })
    
    elif view_type == 'class':
        section = request.args.get('section')

        # Get all students in the section
        cursor.execute('''
            SELECT r.student_no, r.Name, r.LastName, r.Section, r.yr_lvl
            FROM registration r
            WHERE r.Section = ? AND r.access = 'Student' AND r.approval_status != 'Pending'
        ''', (section,))
        
        students = cursor.fetchall()
        students_data = []
        
        for student in students:
            # Get attendance stats for each student - updated with correct month filtering
            cursor.execute('''
                SELECT 
                    COUNT(CASE WHEN LOWER(status) = 'present' THEN 1 END) as present_count,
                    COUNT(CASE WHEN LOWER(status) = 'absent' THEN 1 END) as absent_count,
                    COUNT(CASE WHEN LOWER(status) = 'late' THEN 1 END) as late_count,
                    COUNT(*) as total_count
                FROM attendance 
                WHERE student_id = ? AND strftime('%m', substr(attendance_date, 1, 10)) = ?
            ''', (student['student_no'], "{:02d}".format(sql_month)))
            
            stats = cursor.fetchone()
            
            attendance_rate = round((stats['present_count'] / stats['total_count']) * 100) if stats['total_count'] > 0 else 0
            
            students_data.append({
                **dict(student),
                'stats': {
                    'present': stats['present_count'],
                    'absent': stats['absent_count'],
                    'late': stats['late_count'],
                    'attendanceRate': attendance_rate
                }
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'viewType': 'class',
            'section': section,
            'students': students_data,
            'month': month  # Keep the 0-indexed month for JavaScript
        })


@app.route('/get_student_attendance')
def get_student_attendance():
    if not session.get('access'):
        return jsonify({'success': False, 'error': 'Not logged in'})
    
    # Get year and month from request parameters
    year = request.args.get('year', type=int)
    month = request.args.get('month', type=int)
    
    if not year or not month:
        return jsonify({'success': False, 'error': 'Missing parameters'})
    
    # Get student ID from session
    student_id = session.get('student_id')
    
    # Connect to database
    conn = sqlite3.connect('dbsams1.db')
    conn.row_factory = sqlite3.Row
    
    try:
        # Query for attendance data
        # Adjust this query based on your actual database schema
        attendance_records = conn.execute(
            '''SELECT date, status FROM attendance 
               WHERE student_id = ? 
               AND strftime('%Y', date) = ? 
               AND strftime('%m', date) = ?''',
            (student_id, str(year), str(month).zfill(2))
        ).fetchall()
        
        # Process attendance data
        attendance_data = {}
        present_count = 0
        absent_count = 0
        late_count = 0
        
        for record in attendance_records:
            date_str = record['date']  # Assuming date is stored as YYYY-MM-DD
            status = record['status'].lower()
            attendance_data[date_str] = status
            
            if status == 'present':
                present_count += 1
            elif status == 'absent':
                absent_count += 1
            elif status == 'late':
                late_count += 1
        
        # Calculate attendance rate
        total_days = present_count + absent_count + late_count
        attendance_rate = round((present_count / total_days) * 100) if total_days > 0 else 0
        
        return jsonify({
            'success': True,
            'attendance_data': attendance_data,
            'stats': {
                'present_count': present_count,
                'absent_count': absent_count,
                'late_count': late_count,
                'attendance_rate': attendance_rate
            }
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})
    
    finally:
        conn.close()
        
        
@app.route('/get_student_info/<student_no>')
def get_student_info(student_no):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT Name, LastName, Course, Section, yr_lvl 
        FROM registration 
        WHERE student_no = ? AND approval_status != 'Pending'
    ''', (student_no,))
    
    student = cursor.fetchone()
    conn.close()
    
    if student:
        return jsonify({
            'success': True,
            'student': dict(student)
        })
    else:
        return jsonify({
            'success': False,
            'message': 'Student not found'
        })
    
# Function to create necessary tables if they don't exist
def init_db():
    conn = sqlite3.connect('dbsams1.db')
    cursor = conn.cursor()
    
    
    conn.commit()
    conn.close()
#-------------------------------END OF ATTENDANCE MANAGEMENT------------------------#


#----------------------SAVE/UPDATE ASSESSMENTS TO CHANGE THE STATUS-----------------#
from datetime import datetime
import sqlite3
from flask import request, flash, redirect, url_for

@app.route('/save_assessments', methods=['POST'])
def save_assessments():
    try:
        conn = sqlite3.connect('dbsams1.db', timeout=10)
        cursor = conn.cursor()

        form_data = request.form.to_dict()

        # Group fields by assessment index
        assessments = {}
        for key, value in form_data.items():
            if key.startswith("assessments["):
                try:
                    # Extract index and field name from the key
                    parts = key.split('[')
                    index = int(parts[1].replace(']', ''))  # Get the index
                    field = parts[2].replace(']', '')  # Get the field name
                    if index not in assessments:
                        assessments[index] = {}
                    assessments[index][field] = value  # Store field value for each assessment
                except Exception as e:
                    print(f"Skipping malformed key: {key} | Error: {e}")

        # Process each grouped assessment
        for index in sorted(assessments.keys()):
            item = assessments[index]
            title = item.get('title')
            subject = item.get('subject')
            assessment_type = item.get('type')  # This will be Prelim, Midterm, or Departmental
            available_until_str = item.get('available_until')
            status = item.get('status')

            # Check if required fields are filled
            if not title or not subject:
                flash("Title and Subject are required for each assessment.", "error")
                continue

            # Validate and format the available_until date
            try:
                # Parse the datetime-local input format
                available_until = datetime.strptime(available_until_str, '%Y-%m-%dT%H:%M')
                available_until = available_until.strftime('%Y-%m-%d %H:%M:%S')
            except Exception as e:
                flash(f"Invalid date format for assessment titled '{title}'. Error: {str(e)}", "error")
                continue

            # Check if an assessment with the same title, subject, and type already exists
            cursor.execute(
                "SELECT id FROM assessments WHERE title = ? AND subject = ? AND type = ?",
                (title, subject, assessment_type)
            )
            existing = cursor.fetchone()

            if existing:
                # If the assessment exists, update it
                cursor.execute(
                    "UPDATE assessments SET available_until = ?, status = ? WHERE id = ?",
                    (available_until, status, existing[0])
                )
                assessment_id = existing[0]
            else:
                # Insert new assessment if it doesn't exist
                cursor.execute(
                    "INSERT INTO assessments (title, subject, type, available_until, status) VALUES (?, ?, ?, ?, ?)",
                    (title, subject, assessment_type, available_until, status)
                )
                assessment_id = cursor.lastrowid

        # Commit the transaction
        conn.commit()
        flash("Assessments saved successfully.", "success")

    except sqlite3.OperationalError as e:
        conn.rollback()
        flash(f"Database error: {e}", "error")
        print(f"Database error: {e}")

    except Exception as e:
        conn.rollback()
        flash(f"Error saving assessments: {e}", "error")
        print(f"Error: {e}")

    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('admin_assessment'))


#---------------END OF SAVE/UPDATE ASSESSMENTS TO CHANGE THE STATUS------------#

#---------------DELETE ASSESSMENTS------------------#
@app.route('/delete-assessment/<int:assessment_id>', methods=['POST'])
def delete_assessment(assessment_id):
    try:
        conn = sqlite3.connect('dbsams1.db')
        conn.execute("PRAGMA foreign_keys = OFF")  # Temporarily disable foreign key checks
        cursor = conn.cursor()

        # Remove dependent records first
        cursor.execute("DELETE FROM student_answers WHERE assessment_id = ?", (assessment_id,))
        cursor.execute("DELETE FROM assessment_scores WHERE assessment_id = ?", (assessment_id,))
        
        # Delete the assessment record
        cursor.execute("DELETE FROM assessments WHERE id = ?", (assessment_id,))
        conn.commit()

        conn.execute("PRAGMA foreign_keys = ON")  # Re-enable foreign key checks
        flash("Assessment deleted successfully!", "success")

        conn.close()
        return redirect(url_for('admin_assessment'))

    except Exception as e:
        flash("Error deleting assessment: " + str(e), "error")
        return redirect(url_for('admin_assessment'))


#------------------------END OF DELETE ASSESSMENTS ADMIN------------------------#
    
# Initialize database on app startup
init_db()

if __name__ == '__main__':
    app.run(debug=True)

