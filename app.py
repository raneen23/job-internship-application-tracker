import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, session, flash
from database import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")


@app.route('/')
def home():
    return redirect('/register')


@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        hashed_password = generate_password_hash(password)

        db = get_db_connection()
        cursor = db.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                (name, email, hashed_password)
            )

            db.commit()

            flash("Registration successful! You can now login.")

            return redirect('/login')

        except Exception:
            db.rollback()
            flash("This email may already be registered.")

        finally:
            cursor.close()
            db.close()

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )

        user = cursor.fetchone()

        cursor.close()
        db.close()

        if user and check_password_hash(user[3], password):

            session['user_id'] = user[0]
            session['user_name'] = user[1]

            return redirect('/dashboard')

        else:
            flash("Invalid email or password.")

    return render_template('login.html')

@app.route('/dashboard')
def dashboard():

    # Check whether the user is logged in
    if 'user_id' not in session:
        return redirect('/login')

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        SELECT
            COUNT(*) AS total,
            SUM(application_type = 'Job') AS jobs,
            SUM(application_type = 'Internship') AS internships,
            SUM(status = 'Interview') AS interviews,
            SUM(status = 'Selected') AS selected
        FROM applications
        WHERE user_id = %s
    """, (session['user_id'],))

    stats = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        'dashboard.html',
        total=stats[0] or 0,
        jobs=stats[1] or 0,
        internships=stats[2] or 0,
        interviews=stats[3] or 0,
        selected=stats[4] or 0
    )


@app.route('/logout')
def logout():

    session.clear()

    return redirect('/login')

@app.route('/add-application', methods=['GET', 'POST'])
def add_application():

    # Check login
    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':

        company_name = request.form['company_name']
        job_title = request.form['job_title']
        application_type = request.form['application_type']
        location = request.form['location']
        application_date = request.form['application_date'] or None
        status = request.form['status']
        job_link = request.form['job_link']
        notes = request.form['notes']

        db = get_db_connection()
        cursor = db.cursor()

        try:
            cursor.execute("""
                INSERT INTO applications
                (user_id, company_name, job_title, application_type,
                 location, application_date, status, job_link, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                session['user_id'],
                company_name,
                job_title,
                application_type,
                location,
                application_date,
                status,
                job_link,
                notes
            ))

            db.commit()

            flash("Application added successfully!")

            return redirect('/dashboard')

        except Exception as e:
            db.rollback()
            flash("Unable to save application. Please try again.")
            print("Database error:", e)

        finally:
            cursor.close()
            db.close()

    return render_template('add_application.html')

@app.route('/applications')
def applications():

    # Check whether the user is logged in
    if 'user_id' not in session:
        return redirect('/login')

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "SELECT * FROM applications WHERE user_id = %s ORDER BY id DESC",
        (session['user_id'],)
    )

    applications = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'applications.html',
        applications=applications
    )


if __name__ == '__main__':
    app.run(debug=True)