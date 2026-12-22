from flask import Flask
from database import get_db_connection

app = Flask(__name__)

@app.route('/')
def home():
    return """
    <h1>Job & Internship Application Tracker</h1>
    <h2>Welcome!</h2>
    <p>Your Flask application is running successfully.</p>
    """

@app.route('/test-db')
def test_db():
    try:
        db = get_db_connection()
        db.close()
        return "MySQL Database Connected Successfully!"
    except Exception as e:
        return f"Database Connection Failed: {e}"

if __name__ == '__main__':
    app.run(debug=True)