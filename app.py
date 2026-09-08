
from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
from datetime import datetime,timedelta
app = Flask(__name__)

app.secret_key = "studentplannersecret"

# =========================
# DATABASE
# =========================

def create_table():

    conn = sqlite3.connect("users.db")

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
    cursor.execute("""

CREATE TABLE IF NOT EXISTS user_preferences (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    username TEXT UNIQUE,

    reminder_time TEXT

)

""")
    cursor.execute("""

    CREATE TABLE IF NOT EXISTS topics (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        username TEXT,

        subject TEXT,

        topic_name TEXT,

        completed INTEGER DEFAULT 0

    )

    """)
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

    UNIQUE(username, subject, study_date)

)

""")
    conn.commit()
    conn.close()

create_table()
try:

    conn = sqlite3.connect("users.db")

    cursor = conn.cursor()

    cursor.execute("""

    ALTER TABLE study_plans

    ADD COLUMN completed INTEGER DEFAULT 0

    """)

    conn.commit()

    conn.close()

except:

    pass

# =========================
# HOME
# =========================

@app.route("/")
@app.route("/")
def home():

    if "username" not in session:

        return redirect("/login")

    username = session["username"]

    conn = sqlite3.connect("users.db")

    cursor = conn.cursor()

    # =========================
    # LOAD SUBJECTS
    # =========================

    cursor.execute(

        """

        SELECT subject, exam_date, marks

        FROM subjects

        WHERE username=?

        """,

        (username,)
    )

    data = cursor.fetchall()

    # =========================
    # LOAD STUDY PLANS
    # =========================

    cursor.execute(

        """

        SELECT

            subject,

            topic,

            study_date,

            hours,
            completed

        FROM study_plans

        WHERE username=?

        """,

        (username,)
    )

    plans = cursor.fetchall()

    yesterday = (

        datetime.now() - timedelta(days=1)

    ).strftime("%Y-%m-%d")

    cursor.execute("""

    SELECT

        subject,

        topic,

        study_date

    FROM study_plans

    WHERE username=?
    AND study_date=?
    AND completed=0

    """,

    (

        username,

        yesterday

    )

    )

    missed_tasks = cursor.fetchall()
    # =========================
    # LOAD REMINDER PREFERENCE
    # =========================

    cursor.execute(

        """

        SELECT reminder_time

        FROM user_preferences

        WHERE username=?

        """,

        (username,)
    )

    pref = cursor.fetchone()

    reminder_time = ""

    if pref:

        reminder_time = pref[0]

    # =========================
    # BUILD SUBJECTS LIST
    # =========================

    subjects = []

    for item in data:

        cursor.execute(

            """

            SELECT topic_name, completed

            FROM topics

            WHERE username=?

            AND subject=?

            """,

            (

                username,

                item[0]

            )
        )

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

        security_answer = request.form["security_answer"].strip()

        conn = sqlite3.connect("users.db")

        cursor = conn.cursor()

        cursor.execute(

            """

            SELECT *

            FROM users

            WHERE LOWER(username)=LOWER(?)

            """,

            (username,)
        )

        existing_user = cursor.fetchone()

        if existing_user:

            conn.close()

            return "❌ Username already exists"

        cursor.execute(

            """

            INSERT INTO users (

                username,
                password,
                security_answer

            )

            VALUES (?, ?, ?)

            """,

            (

                username,
                password,
                security_answer

            )
        )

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

        conn = sqlite3.connect("users.db")

        cursor = conn.cursor()

        cursor.execute(

            """

            SELECT *

            FROM users

            WHERE LOWER(username)=LOWER(?)

            AND password=?

            """,

            (

                username,
                password

            )
        )

        user = cursor.fetchone()

        conn.close()

        if user:

            session["username"] = user[1]

            return redirect("/")

        else:

            return "❌ Invalid Username or Password"

    return render_template("login.html")

# =========================
# LOGOUT
# =========================

@app.route("/logout")
def logout():

    session.pop("username", None)

    return redirect("/login")

# =========================
# ADD SUBJECT
# =========================

@app.route("/add_subject", methods=["POST"])
def add_subject():

    if "username" not in session:

        return jsonify({
            "message": "User not logged in"
        })

    data = request.json

    subject = data["subject"]

    deadline = data["deadline"]

    marks = data["marks"]

    username = session["username"]

    conn = sqlite3.connect("users.db")

    cursor = conn.cursor()

    cursor.execute(

        """

        INSERT INTO subjects (

            username,
            subject,
            exam_date,
            marks

        )

        VALUES (?, ?, ?, ?)

        """,

        (

            username,
            subject,
            deadline,
            marks

        )
    )

    default_topics = [
        "Topic 1",
        "Topic 2",
        "Revision"
    ]

    for topic in default_topics:

        cursor.execute(
            """
            INSERT INTO topics (
                username,
                subject,
                topic_name,
                completed
            )
            VALUES (?, ?, ?, 0)
            """,
            (
                username,
                subject,
                topic
            )
        )

    conn.commit()

    conn.close()

    return jsonify({
        "message": "Subject Saved"
    })
@app.route(
    "/update_subject",
    methods=["POST"]
)
def update_subject():

    data = request.json

    username = session["username"]

    old_subject = data["old_subject"]

    new_subject = data["new_subject"]

    deadline = data["deadline"]

    marks = data["marks"]

    conn = sqlite3.connect(
        "users.db"
    )

    cursor = conn.cursor()

    # subjects table

    cursor.execute(

        """

        UPDATE subjects

        SET

        subject=?,

        exam_date=?,

        marks=?

        WHERE

        username=?

        AND

        subject=?

        """,

        (

            new_subject,

            deadline,

            marks,

            username,

            old_subject

        )

    )

    # topics table

    cursor.execute(

        """

        UPDATE topics

        SET subject=?

        WHERE

        username=?

        AND

        subject=?

        """,

        (

            new_subject,

            username,

            old_subject

        )

    )

    # study_plans table

    cursor.execute(

        """

        UPDATE study_plans

        SET subject=?

        WHERE

        username=?

        AND

        subject=?

        """,

        (

            new_subject,

            username,

            old_subject

        )

    )

    conn.commit()

    conn.close()

    return jsonify({

        "message":

        "Updated Successfully"

    })
@app.route(
    "/delete_subject",
    methods=["POST"]
)
def delete_subject():

    if "username" not in session:

        return jsonify({

            "message":
            "Not logged in"

        })

    data = request.json

    subject = data["subject"]

    username = session["username"]

    conn = sqlite3.connect(
        "users.db"
    )

    cursor = conn.cursor()

    # Subjects

    cursor.execute(

        """

        DELETE FROM subjects

        WHERE username=?

        AND subject=?

        """,

        (

            username,

            subject

        )

    )

    # Topics

    cursor.execute(

        """

        DELETE FROM topics

        WHERE username=?

        AND subject=?

        """,

        (

            username,

            subject

        )

    )

    # Study Plans

    cursor.execute(

        """

        DELETE FROM study_plans

        WHERE username=?

        AND subject=?

        """,

        (

            username,

            subject

        )

    )

    conn.commit()

    conn.close()

    return jsonify({

        "message":

        "Deleted Successfully"

    })
@app.route("/save_reminder", methods=["POST"])
def save_reminder():

    if "username" not in session:
        return jsonify({"message": "Login Required"})

    data = request.json

    reminder_time = data["reminder_time"]

    username = session["username"]

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""

    INSERT OR REPLACE INTO user_preferences
    (username, reminder_time)

    VALUES (?, ?)

    """,

    (username, reminder_time))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Reminder Saved"
    })

@app.route("/save_plan", methods=["POST"])
def save_plan():

    if "username" not in session:

        return jsonify({
            "message": "Not logged in"
        })

    data = request.json

    conn = sqlite3.connect("users.db")

    cursor = conn.cursor()

    cursor.execute(

        """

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

        """,

        (

            session["username"],

            data["subject"],

            data["topic"],

            data["study_date"],

            data["hours"],

            data["priority"],

            data["completed"]

        )

    )

    conn.commit()

    conn.close()

    return jsonify({

        "message": "Plan Saved"

    })
@app.route(
    "/complete_plan",
    methods=["POST"]
)
def complete_plan():

    data = request.json

    username = session["username"]

    subject = data["subject"]

    topic = data["topic"]

    study_date = data["study_date"]

    conn = sqlite3.connect("users.db")

    cursor = conn.cursor()

    cursor.execute("""

    UPDATE study_plans

    SET completed=1

    WHERE username=?
    AND subject=?
    AND topic=?
    AND study_date=?

    """,

    (

        username,

        subject,

        topic,

        study_date

    ))

    conn.commit()

    conn.close()

    return jsonify({

        "message":
        "Plan completed"

    })
@app.route("/clear_plans", methods=["POST"])
def clear_plans():

    conn = sqlite3.connect("users.db")

    cursor = conn.cursor()

    cursor.execute(

        """

        DELETE FROM study_plans

        WHERE username=?

        """,

        (session["username"],)

    )

    conn.commit()

    conn.close()

    return jsonify({
        "message": "Old Plans Deleted"
    })
@app.route("/update_topic", methods=["POST"])
def update_topic():

    data = request.json

    username = session["username"]

    subject = data["subject"]

    topic_name = data["topic_name"]

    completed = data["completed"]

    conn = sqlite3.connect("users.db")

    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE topics
        SET completed=?
        WHERE username=?
        AND subject=?
        AND topic_name=?
        """,
        (
            completed,
            username,
            subject,
            topic_name
        )
    )

    conn.commit()

    conn.close()

    return jsonify({
        "message": "Topic Updated"
    })
# =========================
# FORGOT PASSWORD
# =========================

@app.route(
    "/forgot_password",
    methods=["GET", "POST"]
)
def forgot_password():

    if request.method == "POST":

        username = request.form["username"].strip().lower()

        security_answer = request.form["security_answer"].strip()

        conn = sqlite3.connect("users.db")

        cursor = conn.cursor()

        cursor.execute(

            """

            SELECT *

            FROM users

            WHERE LOWER(username)=LOWER(?)

            AND LOWER(security_answer)=LOWER(?)

            """,

            (

                username,
                security_answer

            )
        )

        user = cursor.fetchone()

        conn.close()

        if user:

            session["reset_user"] = username

            return redirect("/reset_password")

        else:

            return "❌ Invalid Username or Security Answer"

    return render_template(
        "forgot_password.html"
    )

# =========================
# RESET PASSWORD
# =========================

@app.route(
    "/reset_password",
    methods=["GET", "POST"]
)
def reset_password():

    if "reset_user" not in session:

        return redirect("/forgot_password")

    if request.method == "POST":

        new_password = request.form["new_password"]

        confirm_password = request.form["confirm_password"]

        if new_password != confirm_password:

            return "❌ Passwords do not match"

        username = session["reset_user"]

        conn = sqlite3.connect("users.db")

        cursor = conn.cursor()

        cursor.execute(

            """

            UPDATE users

            SET password=?

            WHERE username=?

            """,

            (

                new_password,
                username

            )
        )

        conn.commit()

        conn.close()

        session.pop("reset_user", None)

        return redirect("/login")

    return render_template(
        "reset_password.html"
    )

# =========================
# RUN APP
# =========================

if __name__ == "__main__":

    app.run(debug=True)
