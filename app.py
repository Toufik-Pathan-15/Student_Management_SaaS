
import os
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError

app = Flask(__name__)

# Application configuration
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "student-management-dev-key"
)

# Database configuration
database_url = os.environ.get("DATABASE_URL")

if database_url:
    # Normalize older Render PostgreSQL URLs
    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://", "postgresql://", 1
        )
    app.config["SQLALCHEMY_DATABASE_URI"] = postgresql://studentadmin:Oxu8F51QjbqGUbHpu15JIAglQ0yxQtpn@dpg-dcll28gu01pc73e7l64g-a/studentdb_0slk
else:
    # Local development fallback
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///students.db"
    )

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# Student database model
class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    roll_no = db.Column(
        db.String(30),
        unique=True,
        nullable=False
    )

    department = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )


# Home / Dashboard
@app.route("/")
def index():
    search = request.args.get("search", "").strip()

    query = Student.query

    if search:
        pattern = f"%{search}%"

        query = query.filter(
            or_(
                Student.name.ilike(pattern),
                Student.roll_no.ilike(pattern),
                Student.department.ilike(pattern),
                Student.email.ilike(pattern)
            )
        )

    students = query.order_by(Student.id.desc()).all()

    total_students = Student.query.count()

    total_departments = db.session.query(
        Student.department
    ).distinct().count()

    return render_template(
        "index.html",
        students=students,
        total_students=total_students,
        total_departments=total_departments,
        search=search
    )


# Add Student
@app.route("/add", methods=["GET", "POST"])
def add_student():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        department = request.form.get("department", "").strip()
        email = request.form.get("email", "").strip().lower()

        if not all([name, roll_no, department, email]):
            flash("Please fill in all fields.", "error")
            return render_template("add_student.html")

        if Student.query.filter_by(roll_no=roll_no).first():
            flash("Roll number already exists.", "error")
            return render_template("add_student.html")

        if Student.query.filter_by(email=email).first():
            flash("Email already exists.", "error")
            return render_template("add_student.html")

        student = Student(
            name=name,
            roll_no=roll_no,
            department=department,
            email=email
        )

        try:
            db.session.add(student)
            db.session.commit()

            flash("Student added successfully!", "success")
            return redirect(url_for("index"))

        except SQLAlchemyError:
            db.session.rollback()
            flash("Unable to save student. Please try again.", "error")

    return render_template("add_student.html")


# Update Student
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_student(id):

    student = db.get_or_404(Student, id)

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        department = request.form.get("department", "").strip()
        email = request.form.get("email", "").strip().lower()

        if not all([name, roll_no, department, email]):
            flash("Please fill in all fields.", "error")
            return render_template(
                "edit_student.html",
                student=student
            )

        duplicate_roll = Student.query.filter(
            Student.roll_no == roll_no,
            Student.id != id
        ).first()

        duplicate_email = Student.query.filter(
            Student.email == email,
            Student.id != id
        ).first()

        if duplicate_roll:
            flash("Roll number already exists.", "error")
            return render_template(
                "edit_student.html",
                student=student
            )

        if duplicate_email:
            flash("Email already exists.", "error")
            return render_template(
                "edit_student.html",
                student=student
            )

        student.name = name
        student.roll_no = roll_no
        student.department = department
        student.email = email

        try:
            db.session.commit()
            flash("Student updated successfully!", "success")
            return redirect(url_for("index"))

        except SQLAlchemyError:
            db.session.rollback()
            flash("Unable to update student.", "error")

    return render_template(
        "edit_student.html",
        student=student
    )


# Delete Student
@app.route("/delete/<int:id>", methods=["POST"])
def delete_student(id):

    student = db.get_or_404(Student, id)

    try:
        db.session.delete(student)
        db.session.commit()

        flash("Student deleted successfully!", "success")

    except SQLAlchemyError:
        db.session.rollback()
        flash("Unable to delete student.", "error")

    return redirect(url_for("index"))


# Database initialization
with app.app_context():
    db.create_all()


# Run application locally
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=os.environ.get("FLASK_DEBUG") == "1"
    )
