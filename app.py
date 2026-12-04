from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector
from services.matching import match_student_with_lecturers, score_opportunity_for_student

app = Flask(__name__)
app.secret_key = "campus_link_ai_secret_key"


def get_db_connection():
    print("connecting to mariaDB...", flush=True)
    return mysql.connector.connect(
        host="127.0.0.1",
        user="root",
        password="",
        database="campus_link_ai",
        connection_timeout=5,
    )


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        role = request.form.get("role", "student").strip().lower()
        department = request.form.get("department", "").strip()
        skills = request.form.get("skills", "").strip()

        if not full_name or not email or not password:
            return "Please fill in all required fields. <a href='/register'>Try Again</a>"

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT user_id FROM users WHERE email = %s;", (email,))
        existing_user = cursor.fetchone()
        if existing_user:
            cursor.close()
            conn.close()
            return "An account with that email already exists. <a href='/login'>Login</a>"

        cursor.execute(
            """
            INSERT INTO users (full_name, email, password, role, department, skills)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (full_name, email, password, role, department, skills),
        )
        conn.commit()
        cursor.close()
        conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    print("Hit /login route", flush=True)
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM users WHERE email = %s;",
            (email,),
        )
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if not user:
            return "No account found with that email. <a href='/login'>Try Again</a>"

        session["user_id"] = user["user_id"]
        session["full_name"] = user["full_name"]
        session["email"] = user["email"]
        session["role"] = user["role"]

        if user["role"] == "student":
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                "SELECT user_id, full_name, email FROM users WHERE role = 'lecturer';"
            )
            lecturers = cursor.fetchall()

            cursor.execute(
                "SELECT opportunity_id, title, department, description, posted_by FROM opportunities ORDER BY created_at DESC;"
            )
            opportunities = cursor.fetchall()

            scored_opportunities = [
                score_opportunity_for_student(user, opp) for opp in opportunities
            ]
            scored_opportunities.sort(key=lambda item: item["match_score"], reverse=True)

            cursor.execute(
                """
                SELECT a.opportunity_id, o.title, o.department, a.status, a.applied_at
                FROM applications a
                JOIN opportunities o ON a.opportunity_id = o.opportunity_id
                WHERE a.student_id = %s
                ORDER BY a.applied_at DESC;
                """,
                (user["user_id"],),
            )
            my_applications = cursor.fetchall()

            applied_opportunity_ids = {
                app_item["opportunity_id"] for app_item in my_applications
            }

            cursor.close()
            conn.close()

            matches = match_student_with_lecturers(user, lecturers)
            return render_template(
                "student_Dashboard.html",
                user=user,
                matches=matches,
                opportunities=scored_opportunities,
                my_applications=my_applications,
                applied_opportunity_ids=applied_opportunity_ids,
            )

        elif user["role"] == "lecturer":
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT a.application_id, a.student_name, a.student_email, a.status,
                       o.title AS opportunity_title, o.department
                FROM applications a
                JOIN opportunities o ON a.opportunity_id = o.opportunity_id
                ORDER BY a.applied_at DESC;
                """
            )
            applications = cursor.fetchall()
            cursor.close()
            conn.close()

            return render_template(
                "lecturer_dashboard.html",
                user=user,
                applications=applications,
            )

        elif user["role"] == "admin":
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT user_id, full_name, email, role FROM users;")
            users = cursor.fetchall()
            cursor.execute("SELECT * FROM opportunities ORDER BY created_at DESC;")
            opportunities = cursor.fetchall()
            cursor.close()
            conn.close()

            return render_template(
                "admin_dashboard.html",
                user=user,
                users=users,
                opportunities=opportunities,
            )

    return render_template("login.html")


@app.route("/apply/<int:opportunity_id>", methods=["POST"])
def apply_opportunity(opportunity_id):
    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("login"))

    student_id = session["user_id"]
    student_name = session.get("full_name", "")
    student_email = session.get("email", "")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT application_id
        FROM applications
        WHERE opportunity_id = %s AND student_id = %s;
        """,
        (opportunity_id, student_id),
    )
    existing = cursor.fetchone()

    if existing:
        cursor.close()
        conn.close()
        return "You have already applied for this opportunity. <a href='/login'>Back to Dashboard</a>"

    cursor.execute(
        """
        INSERT INTO applications (opportunity_id, student_id, student_name, student_email, status)
        VALUES (%s, %s, %s, %s, 'Pending');
        """,
        (opportunity_id, student_id, student_name, student_email),
    )
    conn.commit()
    cursor.close()
    conn.close()

    return "Application submitted! <a href='/login'>Back to Dashboard</a>"


@app.route("/application/<int:application_id>/<string:new_status>", methods=["POST"])
def update_application_status(application_id, new_status):
    if "user_id" not in session or session.get("role") not in ("lecturer", "admin"):
        return redirect(url_for("login"))

    allowed_statuses = {"Pending", "Approved", "Rejected"}
    formatted_status = new_status.capitalize()
    if formatted_status not in allowed_statuses:
        return "Invalid status. <a href='/login'>Back to Dashboard</a>"

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE applications SET status = %s WHERE application_id = %s;",
        (formatted_status, application_id),
    )
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for("login"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)