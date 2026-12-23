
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


# ---------------------------------------
# 1. Flask Application Configuration
# ---------------------------------------

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "student-management-secret-key"
)


# ---------------------------------------
# 2. Database Configuration
# ---------------------------------------

database_url = os.environ.get("DATABASE_URL")

if database_url:
    # Convert Render's older PostgreSQL URL format
    # into the standard PostgreSQL URL format.
    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://",
            "postgresql://",
            1
        )

    app.config["SQLALCHEMY_DATABASE_URI"] = database_url

else:
    # Local development database
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///students.db"
    )

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# ---------------------------------------
# 3. Student Database Model
# ---------------------------------------

class Student(db.Model):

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

    def __repr__(self):
        return f"<Student {self.name}>"


# ---------------------------------------
# 4. Home Page / Dashboard / Search
# ---------------------------------------

@app.route("/")
def index():

    search_query = request.args.get(
        "search",
        ""
    ).strip()

    if search_query:

        students = Student.query.filter(
            or_(
                Student.name.ilike(f"%{search_query}%"),
                Student.roll_no.ilike(f"%{search_query}%"),
                Student.department.ilike(f"%{search_query}%"),
                Student.email.ilike(f"%{search_query}%")
            )
        ).order_by(Student.id.desc()).all()

    else:

        students = Student.query.order_by(
            Student.id.desc()
        ).all()

    total_students = Student.query.count()

    total_departments = db.session.query(
        Student.department
    ).distinct().count()

    return render_template(
        "index.html",
        students=students,
        total_students=total_students,
        total_departments=total_departments,
        search_query=search_query
    )


# ---------------------------------------
# 5. Add Student
# ---------------------------------------

@app.route("/add", methods=["GET", "POST"])
def add_student():

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        roll_no = request.form.get(
            "roll_no", ""
        ).strip()

        department = request.form.get(
            "department", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip()

        if not all([name, roll_no, department, email]):

            flash(
                "Please fill in all fields.",
                "danger"
            )

            return redirect(url_for("add_student"))

        existing_student = Student.query.filter(
            or_(
                Student.roll_no == roll_no,
                Student.email == email
            )
        ).first()

        if existing_student:

            flash(
                "Roll number or email already exists.",
                "danger"
            )

            return redirect(url_for("add_student"))

        try:

            new_student = Student(
                name=name,
                roll_no=roll_no,
                department=department,
                email=email
            )

            db.session.add(new_student)
            db.session.commit()

            flash(
                "Student added successfully!",
                "success"
            )

            return redirect(url_for("index"))

        except SQLAlchemyError:

            db.session.rollback()

            flash(
                "Unable to add student. Please try again.",
                "danger"
            )

            return redirect(url_for("add_student"))

    return render_template("add_student.html")


# ---------------------------------------
# 6. Edit Student
# ---------------------------------------

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_student(id):

    student = db.get_or_404(Student, id)

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        roll_no = request.form.get(
            "roll_no", ""
        ).strip()

        department = request.form.get(
            "department", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip()

        if not all([name, roll_no, department, email]):

            flash(
                "Please fill in all fields.",
                "danger"
            )

            return redirect(
                url_for("edit_student", id=id)
            )

        duplicate_student = Student.query.filter(
            Student.id != id,
            or_(
                Student.roll_no == roll_no,
                Student.email == email
            )
        ).first()

        if duplicate_student:

            flash(
                "Roll number or email already belongs to another student.",
                "danger"
            )

            return redirect(
                url_for("edit_student", id=id)
            )

        try:

            student.name = name
            student.roll_no = roll_no
            student.department = department
            student.email = email

            db.session.commit()

            flash(
                "Student updated successfully!",
                "success"
            )

            return redirect(url_for("index"))

        except SQLAlchemyError:

            db.session.rollback()

            flash(
                "Unable to update student. Please try again.",
                "danger"
            )

            return redirect(
                url_for("edit_student", id=id)
            )

    return render_template(
        "edit_student.html",
        student=student
    )


# ---------------------------------------
# 7. Delete Student
# ---------------------------------------

@app.route("/delete/<int:id>", methods=["POST"])
def delete_student(id):

    student = db.get_or_404(Student, id)

    try:

        db.session.delete(student)
        db.session.commit()

        flash(
            "Student deleted successfully!",
            "success"
        )

    except SQLAlchemyError:

        db.session.rollback()

        flash(
            "Unable to delete student. Please try again.",
            "danger"
        )

    return redirect(url_for("index"))


# ---------------------------------------
# 8. Create Database Tables
# ---------------------------------------

with app.app_context():

    db.create_all()


# ---------------------------------------
# 9. Run Application Locally
# ---------------------------------------

if __name__ == "__main__":

    port = int(
        os.environ.get("PORT", 5000)
    )

    app.run(
        host="0.0.0.0",
        port=port,
        debug=os.environ.get("FLASK_DEBUG") == "1"
    )
