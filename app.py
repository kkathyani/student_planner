
import os
import sqlite3

from pathlib import Path
from datetime import datetime, timedelta

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    session,
    jsonify
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# =========================
# FLASK CONFIGURATION
# =========================

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "local-development-only-change-this"
)

# Local database by default.
# On a hosted service, DATABASE_PATH can point
# to a persistent database directory.

BASE_DIR = Path(__file__).resolve().parent

DATABASE_PATH = os.environ.get(
    "DATABASE_PATH",
    str(BASE_DIR / "users.db")
)

Path(DATABASE_PATH).parent.mkdir(
    parents=True,
    exist_ok=True
)


# =========================
# DATABASE CONNECTION
# =========================

def get_db_connection():

    conn = sqlite3.connect(DATABASE_PATH)

    return conn


# =========================
# PASSWORD / ANSWER HELPERS
# =========================

def verify_secret(stored_value, provided_value):

    if not stored_value:
        return False

    # New hashed passwords and answers
    if stored_value.startswith(("scrypt:", "pbkdf2:")):

        try:
            return check_password_hash(
                stored_value,
                provided_value
            )
        except ValueError:
            return False

    # Compatibility with old plain-text records
    return stored_value == provided_value


def upgrade_secret(conn, username, column, value):

    # Only allow known database columns
    if column not in ("password", "security_answer"):
        return

    hashed_value = generate_password_hash(value)

    cursor = conn.cursor()

    cursor.execute(
        f"""
        UPDATE users
        SET {column}=?
        WHERE username=?
        """,
        (hashed_value, username)
    )


# =========================
# DATABASE INITIALIZATION
# =========================


def create_table():

    conn = get_db_connection()
    cursor = conn.cursor()

    # USERS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            password TEXT,
            security_answer TEXT
        )
    """)

    # SUBJECTS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            subject TEXT,
            exam_date TEXT,
            marks INTEGER
        )
    """)

    # USER PREFERENCES TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_preferences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            reminder_time TEXT
        )
    """)

    # TOPICS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            subject TEXT,
            topic_name TEXT,
            completed INTEGER DEFAULT 0
        )
    """)

    # STUDY PLANS TABLE
    # New databases will use the updated constraint.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS study_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            subject TEXT,
            topic TEXT,
            study_date TEXT,
            hours REAL,
            priority TEXT,
            completed INTEGER DEFAULT 0,
            UNIQUE(username, subject, topic, study_date)
        )
    """)

    # CHECK EXISTING STUDY PLAN COLUMNS
    cursor.execute("PRAGMA table_info(study_plans)")

    columns = [
        column[1]
        for column in cursor.fetchall()
    ]

    # Add completed column if it does not exist
    if "completed" not in columns:

        cursor.execute("""
            ALTER TABLE study_plans
            ADD COLUMN completed INTEGER DEFAULT 0
        """)
    # Add priority column if it does not exist

    if "priority" not in columns:

        cursor.execute("""
            ALTER TABLE study_plans
            ADD COLUMN priority TEXT DEFAULT 'Medium'
        """)

    # CHECK EXISTING UNIQUE CONSTRAINTS
    cursor.execute("PRAGMA index_list(study_plans)")

    indexes = cursor.fetchall()

    old_constraint_exists = False

    for index in indexes:

        # Check only unique indexes
        if index[2] == 1:

            index_name = index[1]

            cursor.execute(
                f'PRAGMA index_info("{index_name}")'
            )

            index_columns = [
                row[2]
                for row in cursor.fetchall()
            ]

            if index_columns == [
                "username",
                "subject",
                "study_date"
            ]:

                old_constraint_exists = True
                break

    # MIGRATE OLD TABLE IF REQUIRED
    if old_constraint_exists:

        print("Migrating study_plans table...")

        cursor.execute("""
            ALTER TABLE study_plans
            RENAME TO study_plans_old
        """)

        cursor.execute("""
            CREATE TABLE study_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                subject TEXT,
                topic TEXT,
                study_date TEXT,
                hours REAL,
                priority TEXT,
                completed INTEGER DEFAULT 0,
                UNIQUE(username, subject, topic, study_date)
            )
        """)

        # Preserve all existing records
        cursor.execute("""
            INSERT INTO study_plans (
                id,
                username,
                subject,
                topic,
                study_date,
                hours,
                priority,
                completed
            )
            SELECT
                id,
                username,
                subject,
                topic,
                study_date,
                hours,
                priority,
                completed
            FROM study_plans_old
        """)

        cursor.execute("""
            DROP TABLE study_plans_old
        """)

        print("Study plans migration completed!")

    conn.commit()
    conn.close()


create_table()


# =========================
# HOME / DASHBOARD
# =========================

@app.route("/")
def home():

    if "username" not in session:
        return redirect("/login")

    username = session["username"]

    conn = get_db_connection()

    cursor = conn.cursor()

    # LOAD SUBJECTS

    cursor.execute("""
        SELECT subject, exam_date, marks
        FROM subjects
        WHERE username=?
    """, (username,))

    data = cursor.fetchall()

    # LOAD STUDY PLANS

    cursor.execute("""
        SELECT subject, topic, study_date, hours, completed
        FROM study_plans
        WHERE username=?
    """, (username,))

    plans = cursor.fetchall()

    # LOAD MISSED TASKS

    yesterday = (
        datetime.now() - timedelta(days=1)
    ).strftime("%Y-%m-%d")

    cursor.execute("""
        SELECT subject, topic, study_date
        FROM study_plans
        WHERE username=?
        AND study_date=?
        AND completed=0
    """, (username, yesterday))

    missed_tasks = cursor.fetchall()

    # LOAD REMINDER PREFERENCE

    cursor.execute("""
        SELECT reminder_time
        FROM user_preferences
        WHERE username=?
    """, (username,))

    pref = cursor.fetchone()

    reminder_time = ""

    if pref:
        reminder_time = pref[0]

    # BUILD SUBJECTS LIST

    subjects = []

    for item in data:

        cursor.execute("""
            SELECT topic_name, completed
            FROM topics
            WHERE username=?
            AND subject=?
        """, (username, item[0]))

        topic_data = cursor.fetchall()

        topics = []

        for topic in topic_data:

            topics.append({
                "name": topic[0],
                "completed": bool(topic[1])
            })

        subjects.append({

            "subject": item[0],

            "deadline": item[1],

            "marks": item[2],

            "topics": topics

        })

    conn.close()

    return render_template(
        "dashboard.html",
        username=username,
        subjects=subjects,
        plans=plans,
        missed_tasks=missed_tasks,
        reminder_time=reminder_time
    )


# =========================
# SIGNUP
# =========================

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        username = request.form["username"].strip().lower()

        password = request.form["password"].strip()

        security_answer = (
            request.form["security_answer"].strip().lower()
        )

        conn = get_db_connection()

        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM users
            WHERE LOWER(username)=LOWER(?)
        """, (username,))

        existing_user = cursor.fetchone()

        if existing_user:

            conn.close()

            return "❌ Username already exists"

        # Hash password and security answer

        hashed_password = generate_password_hash(password)

        hashed_answer = generate_password_hash(security_answer)

        cursor.execute("""
            INSERT INTO users (
                username,
                password,
                security_answer
            )
            VALUES (?, ?, ?)
        """, (
            username,
            hashed_password,
            hashed_answer
        ))

        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("signup.html")


# =========================
# LOGIN
# =========================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"].strip().lower()

        password = request.form["password"].strip()

        conn = get_db_connection()

        cursor = conn.cursor()

        cursor.execute("""
            SELECT username, password
            FROM users
            WHERE LOWER(username)=LOWER(?)
        """, (username,))

        user = cursor.fetchone()

        if user and verify_secret(user[1], password):

            # Upgrade old plain-text password if necessary

            if not user[1].startswith(("scrypt:", "pbkdf2:")):

                upgrade_secret(
                    conn,
                    user[0],
                    "password",
                    password
                )

                conn.commit()

            conn.close()

            session.clear()

            session["username"] = user[0]

            return redirect("/")

        conn.close()

        return "❌ Invalid Username or Password"

    return render_template("login.html")


# =========================
# LOGOUT
# =========================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# =========================
# ADD SUBJECT
# =========================

@app.route("/add_subject", methods=["POST"])
def add_subject():

    if "username" not in session:

        return jsonify({
            "message": "User not logged in"
        }), 401

    data = request.get_json(silent=True) or {}

    subject = data.get("subject")

    deadline = data.get("deadline")

    marks = data.get("marks")

    if not subject or not deadline:

        return jsonify({
            "message": "Subject and exam date are required"
        }), 400

    username = session["username"]

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO subjects (
            username,
            subject,
            exam_date,
            marks
        )
        VALUES (?, ?, ?, ?)
    """, (
        username,
        subject,
        deadline,
        marks
    ))

    default_topics = [
        "Topic 1",
        "Topic 2",
        "Revision"
    ]

    for topic in default_topics:

        cursor.execute("""
            INSERT INTO topics (
                username,
                subject,
                topic_name,
                completed
            )
            VALUES (?, ?, ?, 0)
        """, (
            username,
            subject,
            topic
        ))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Subject Saved"
    })


# =========================
# UPDATE SUBJECT
# =========================

@app.route("/update_subject", methods=["POST"])
def update_subject():

    if "username" not in session:
        return jsonify({"message": "Not logged in"}), 401

    data = request.get_json(silent=True) or {}

    username = session["username"]

    old_subject = data["old_subject"]

    new_subject = data["new_subject"]

    deadline = data["deadline"]

    marks = data["marks"]

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute("""
        UPDATE subjects
        SET subject=?, exam_date=?, marks=?
        WHERE username=? AND subject=?
    """, (
        new_subject,
        deadline,
        marks,
        username,
        old_subject
    ))

    cursor.execute("""
        UPDATE topics
        SET subject=?
        WHERE username=? AND subject=?
    """, (
        new_subject,
        username,
        old_subject
    ))

    cursor.execute("""
        UPDATE study_plans
        SET subject=?
        WHERE username=? AND subject=?
    """, (
        new_subject,
        username,
        old_subject
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Updated Successfully"
    })


# =========================
# DELETE SUBJECT
# =========================

@app.route("/delete_subject", methods=["POST"])
def delete_subject():

    if "username" not in session:
        return jsonify({"message": "Not logged in"}), 401

    data = request.get_json(silent=True) or {}

    subject = data["subject"]

    username = session["username"]

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM subjects
        WHERE username=? AND subject=?
    """, (username, subject))

    cursor.execute("""
        DELETE FROM topics
        WHERE username=? AND subject=?
    """, (username, subject))

    cursor.execute("""
        DELETE FROM study_plans
        WHERE username=? AND subject=?
    """, (username, subject))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Deleted Successfully"
    })


# =========================
# SAVE REMINDER
# =========================

@app.route("/save_reminder", methods=["POST"])
def save_reminder():

    if "username" not in session:
        return jsonify({"message": "Login Required"}), 401

    data = request.get_json(silent=True) or {}

    reminder_time = data["reminder_time"]

    username = session["username"]

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO user_preferences
        (username, reminder_time)
        VALUES (?, ?)
    """, (username, reminder_time))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Reminder Saved"
    })


# =========================
# SAVE STUDY PLAN
# =========================

@app.route("/save_plan", methods=["POST"])
def save_plan():

    if "username" not in session:
        return jsonify({"message": "Not logged in"}), 401

    data = request.get_json(silent=True) or {}

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO study_plans (
            username,
            subject,
            topic,
            study_date,
            hours,
            priority,
            completed
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        session["username"],
        data["subject"],
        data["topic"],
        data["study_date"],
        data["hours"],
        data["priority"],
        data["completed"]
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Plan Saved"
    })


# =========================
# COMPLETE STUDY PLAN
# =========================

@app.route("/complete_plan", methods=["POST"])
def complete_plan():

    if "username" not in session:
        return jsonify({"message": "Not logged in"}), 401

    data = request.get_json(silent=True) or {}

    username = session["username"]

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute("""
        UPDATE study_plans
        SET completed=1
        WHERE username=?
        AND subject=?
        AND topic=?
        AND study_date=?
    """, (
        username,
        data["subject"],
        data["topic"],
        data["study_date"]
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Plan completed"
    })


# =========================
# CLEAR STUDY PLANS
# =========================

@app.route("/clear_plans", methods=["POST"])
def clear_plans():

    if "username" not in session:
        return jsonify({"message": "Not logged in"}), 401

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM study_plans
        WHERE username=?
    """, (session["username"],))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Old Plans Deleted"
    })


# =========================
# UPDATE TOPIC
# =========================

@app.route("/update_topic", methods=["POST"])
def update_topic():

    if "username" not in session:
        return jsonify({"message": "Not logged in"}), 401

    data = request.get_json(silent=True) or {}

    username = session["username"]

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute("""
        UPDATE topics
        SET completed=?
        WHERE username=?
        AND subject=?
        AND topic_name=?
    """, (
        data["completed"],
        username,
        data["subject"],
        data["topic_name"]
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Topic Updated"
    })


# =========================
# FORGOT PASSWORD
# =========================

@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        username = request.form["username"].strip().lower()

        security_answer = (
            request.form["security_answer"].strip().lower()
        )

        conn = get_db_connection()

        cursor = conn.cursor()

        cursor.execute("""
            SELECT username, security_answer
            FROM users
            WHERE LOWER(username)=LOWER(?)
        """, (username,))

        user = cursor.fetchone()

        if user and (
    verify_secret(user[1], security_answer)
    if user[1].startswith(("scrypt:", "pbkdf2:"))
    else user[1].strip().lower() == security_answer
):

            # Upgrade an old plain-text security answer

            if not user[1].startswith(("scrypt:", "pbkdf2:")):

                upgrade_secret(
                    conn,
                    user[0],
                    "security_answer",
                    security_answer
                )

                conn.commit()

            conn.close()

            session["reset_user"] = user[0]

            return redirect("/reset_password")

        conn.close()

        return "❌ Invalid Username or Security Answer"

    return render_template("forgot_password.html")


# =========================
# RESET PASSWORD
# =========================

@app.route("/reset_password", methods=["GET", "POST"])
def reset_password():

    if "reset_user" not in session:
        return redirect("/forgot_password")

    if request.method == "POST":

        new_password = request.form["new_password"]

        confirm_password = request.form["confirm_password"]

        if new_password != confirm_password:
            return "❌ Passwords do not match"

        username = session["reset_user"]

        hashed_password = generate_password_hash(new_password)

        conn = get_db_connection()

        cursor = conn.cursor()

        cursor.execute("""
            UPDATE users
            SET password=?
            WHERE username=?
        """, (
            hashed_password,
            username
        ))

        conn.commit()
        conn.close()

        session.pop("reset_user", None)

        return redirect("/login")

    return render_template("reset_password.html")


# =========================
# RUN APPLICATION
# =========================

if __name__ == "__main__":

    app.run(debug=False)
