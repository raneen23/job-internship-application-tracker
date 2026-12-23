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

    if 'user_id' not in session:
        return redirect('/login')

    db = get_db_connection()
    cursor = db.cursor()

    # Get search and filter values from the URL
    search = request.args.get('search', '')
    selected_type = request.args.get('type', '')
    selected_status = request.args.get('status', '')

    # Base SQL query
    query = "SELECT * FROM applications WHERE user_id = %s"

    # Parameters
    params = [session['user_id']]

    # Search by company name or job title
    if search:
        query += " AND (company_name LIKE %s OR job_title LIKE %s)"
        params.extend(['%' + search + '%', '%' + search + '%'])

    # Filter by application type
    if selected_type:
       query += " AND application_type = %s"
       params.append(selected_type)

    # Filter by application status
    if selected_status:
        query += " AND status = %s"
        params.append(selected_status)

    # Show newest applications first
    query += " ORDER BY id DESC"

    # Execute query
    cursor.execute(query, tuple(params))

    applications = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'applications.html',
        applications=applications,
        search=search,
        selected_type=selected_type,
        selected_status=selected_status
    )

@app.route('/edit-application/<int:id>', methods=['GET', 'POST'])
def edit_application(id):

    # Check whether the user is logged in
    if 'user_id' not in session:
        return redirect('/login')

    db = get_db_connection()
    cursor = db.cursor()

    # Find the application belonging to the logged-in user
    cursor.execute(
        "SELECT * FROM applications WHERE id = %s AND user_id = %s",
        (id, session['user_id'])
    )

    application = cursor.fetchone()

    if not application:
        cursor.close()
        db.close()
        flash("Application not found.")
        return redirect('/applications')

    if request.method == 'POST':

        company_name = request.form['company_name']
        job_title = request.form['job_title']
        application_type = request.form['application_type']
        location = request.form['location']
        application_date = request.form['application_date'] or None
        status = request.form['status']
        job_link = request.form['job_link']
        notes = request.form['notes']

        try:
            cursor.execute("""
                UPDATE applications
                SET company_name = %s,
                    job_title = %s,
                    application_type = %s,
                    location = %s,
                    application_date = %s,
                    status = %s,
                    job_link = %s,
                    notes = %s
                WHERE id = %s AND user_id = %s
            """, (
                company_name,
                job_title,
                application_type,
                location,
                application_date,
                status,
                job_link,
                notes,
                id,
                session['user_id']
            ))

            db.commit()

            flash("Application updated successfully!")
            return redirect('/applications')

        except Exception as e:
            db.rollback()
            print("Update error:", e)
            flash("Unable to update application.")

        finally:
            cursor.close()
            db.close()

        return redirect('/applications')

    cursor.close()
    db.close()

    return render_template(
        'edit_application.html',
        application=application
    )

@app.route('/delete-application/<int:id>', methods=['POST'])
def delete_application(id):

    # Check whether the user is logged in
    if 'user_id' not in session:
        return redirect('/login')

    db = get_db_connection()
    cursor = db.cursor()

    try:
        cursor.execute(
            "DELETE FROM applications WHERE id = %s AND user_id = %s",
            (id, session['user_id'])
        )

        db.commit()

        if cursor.rowcount > 0:
            flash("Application deleted successfully!")
        else:
            flash("Application not found.")

    except Exception as e:
        db.rollback()
        print("Delete error:", e)
        flash("Unable to delete application.")

    finally:
        cursor.close()
        db.close()

    return redirect('/applications')


if __name__ == '__main__':
    app.run(debug=True)