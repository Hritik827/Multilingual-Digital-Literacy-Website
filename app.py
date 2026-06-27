import os
from datetime import datetime
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-change-me")

mysql_url = os.getenv("DATABASE_URL")
if mysql_url:
    app.config["SQLALCHEMY_DATABASE_URI"] = mysql_url
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///digital_literacy.db"

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    language = db.Column(db.String(30), default="English")
    role = db.Column(db.String(20), default="student")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    language = db.Column(db.String(30), nullable=False)
    level = db.Column(db.String(40), nullable=False)
    description = db.Column(db.Text, nullable=False)
    duration = db.Column(db.String(40), nullable=False)
    modules = db.relationship("Module", backref="course", cascade="all, delete-orphan")


class Module(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    content = db.Column(db.Text, nullable=False)
    sort_order = db.Column(db.Integer, default=0)


class QuizQuestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    question = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(255), nullable=False)
    option_b = db.Column(db.String(255), nullable=False)
    option_c = db.Column(db.String(255), nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)


class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    progress = db.Column(db.Integer, default=0)
    quiz_score = db.Column(db.Integer, default=0)
    completed = db.Column(db.Boolean, default=False)
    certificate_code = db.Column(db.String(80))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user = db.relationship("User", backref="enrollments")
    course = db.relationship("Course")


class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "admin":
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)

    return wrapped


def current_user():
    if "user_id" not in session:
        return None
    return db.session.get(User, session["user_id"])


@app.context_processor
def inject_user():
    return {"current_user": current_user()}


@app.route("/")
def home():
    courses = Course.query.limit(3).all()
    return render_template("index.html", courses=courses)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        if User.query.filter_by(email=email).first():
            return render_template("register.html", error="Email is already registered.")
        user = User(
            name=request.form["name"].strip(),
            email=email,
            language=request.form.get("language", "English"),
            password_hash=generate_password_hash(request.form["password"]),
        )
        db.session.add(user)
        db.session.commit()
        session["user_id"] = user.id
        session["role"] = user.role
        return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(email=request.form["email"].strip().lower()).first()
        if not user or not check_password_hash(user.password_hash, request.form["password"]):
            return render_template("login.html", error="Invalid email or password.")
        session["user_id"] = user.id
        session["role"] = user.role
        return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    message = None
    if request.method == "POST":
        message = "If this email exists, a reset link will be sent by the administrator."
    return render_template("forgot_password.html", message=message)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/courses")
def courses():
    language = request.args.get("language")
    query = Course.query
    if language:
        query = query.filter_by(language=language)
    return render_template("courses.html", courses=query.all(), selected_language=language)


@app.route("/course/<int:course_id>")
@login_required
def course_detail(course_id):
    course = db.session.get(Course, course_id)
    if not course:
        return redirect(url_for("courses"))
    enrollment = Enrollment.query.filter_by(user_id=session["user_id"], course_id=course.id).first()
    return render_template("course_detail.html", course=course, enrollment=enrollment)


@app.route("/course/<int:course_id>/enroll", methods=["POST"])
@login_required
def enroll(course_id):
    enrollment = Enrollment.query.filter_by(user_id=session["user_id"], course_id=course_id).first()
    if not enrollment:
        enrollment = Enrollment(user_id=session["user_id"], course_id=course_id, progress=10)
        db.session.add(enrollment)
        db.session.commit()
    return redirect(url_for("course_detail", course_id=course_id))


@app.route("/course/<int:course_id>/progress", methods=["POST"])
@login_required
def update_progress(course_id):
    progress = int(request.form.get("progress", 0))
    enrollment = Enrollment.query.filter_by(user_id=session["user_id"], course_id=course_id).first()
    if enrollment:
        enrollment.progress = max(enrollment.progress, min(progress, 100))
        db.session.commit()
    return redirect(url_for("course_detail", course_id=course_id))


@app.route("/course/<int:course_id>/quiz", methods=["GET", "POST"])
@login_required
def quiz(course_id):
    course = db.session.get(Course, course_id)
    questions = QuizQuestion.query.filter_by(course_id=course_id).all()
    enrollment = Enrollment.query.filter_by(user_id=session["user_id"], course_id=course_id).first()
    if not enrollment:
        return redirect(url_for("course_detail", course_id=course_id))
    if request.method == "POST":
        correct = 0
        for question in questions:
            if request.form.get(f"q{question.id}") == question.correct_option:
                correct += 1
        score = round((correct / len(questions)) * 100) if questions else 0
        enrollment.quiz_score = score
        if score >= 70:
            enrollment.completed = True
            enrollment.progress = 100
            enrollment.certificate_code = enrollment.certificate_code or f"MDL-{enrollment.user_id}-{course_id}-{datetime.utcnow().strftime('%Y%m%d%H%M')}"
        db.session.commit()
        return redirect(url_for("certificate", enrollment_id=enrollment.id) if enrollment.completed else url_for("course_detail", course_id=course_id))
    return render_template("quiz.html", course=course, questions=questions)


@app.route("/certificate/<int:enrollment_id>")
@login_required
def certificate(enrollment_id):
    enrollment = db.session.get(Enrollment, enrollment_id)
    if not enrollment or enrollment.user_id != session["user_id"] or not enrollment.completed:
        return redirect(url_for("dashboard"))
    return render_template("certificate.html", enrollment=enrollment)


@app.route("/dashboard")
@login_required
def dashboard():
    enrollments = Enrollment.query.filter_by(user_id=session["user_id"]).all()
    return render_template("dashboard.html", enrollments=enrollments)


@app.route("/api/progress")
@login_required
def api_progress():
    enrollments = Enrollment.query.filter_by(user_id=session["user_id"]).all()
    return jsonify(
        {
            "labels": [item.course.title for item in enrollments],
            "progress": [item.progress for item in enrollments],
            "quiz": [item.quiz_score for item in enrollments],
        }
    )


@app.route("/contact", methods=["GET", "POST"])
def contact():
    sent = False
    if request.method == "POST":
        db.session.add(
            ContactMessage(
                name=request.form["name"].strip(),
                email=request.form["email"].strip(),
                message=request.form["message"].strip(),
            )
        )
        db.session.commit()
        sent = True
    return render_template("contact.html", sent=sent)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/admin")
@login_required
@admin_required
def admin():
    users = User.query.order_by(User.created_at.desc()).all()
    enrollments = Enrollment.query.order_by(Enrollment.updated_at.desc()).all()
    messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    courses_list = Course.query.all()
    return render_template("admin.html", users=users, enrollments=enrollments, messages=messages, courses=courses_list)


@app.route("/admin/course", methods=["POST"])
@login_required
@admin_required
def admin_course():
    course = Course(
        title=request.form["title"],
        language=request.form["language"],
        level=request.form["level"],
        duration=request.form["duration"],
        description=request.form["description"],
    )
    db.session.add(course)
    db.session.commit()
    return redirect(url_for("admin"))


def seed_data():
    if User.query.filter_by(email="admin@example.com").first():
        return
    admin = User(
        name="Admin",
        email="admin@example.com",
        role="admin",
        language="English",
        password_hash=generate_password_hash("admin123"),
    )
    courses_data = [
        {
            "title": "Digital Basics",
            "language": "English",
            "level": "Beginner",
            "duration": "4 hours",
            "description": "Learn devices, internet safety, search, email, and everyday online services.",
            "modules": [
                ("Using Devices", "Understand smartphones, computers, operating systems, and safe device settings."),
                ("Internet Skills", "Use browsers, search engines, email, and online forms with confidence."),
                ("Cyber Safety", "Recognize phishing, use strong passwords, and protect personal data."),
            ],
            "quiz": [
                ("Which password is strongest?", "12345678", "MyName2024", "River!Blue#82", "C"),
                ("What should you do with a suspicious email link?", "Click quickly", "Verify sender first", "Forward to everyone", "B"),
            ],
        },
        {
            "title": "डिजिटल साक्षरता",
            "language": "Hindi",
            "level": "Beginner",
            "duration": "5 hours",
            "description": "मोबाइल, इंटरनेट, ईमेल, ऑनलाइन सुरक्षा और डिजिटल सेवाओं की बुनियादी जानकारी.",
            "modules": [
                ("मोबाइल का उपयोग", "फोन सेटिंग, ऐप्स और सुरक्षित उपयोग सीखें."),
                ("ऑनलाइन सेवाएं", "सर्च, ईमेल और सरकारी सेवाओं का उपयोग करें."),
                ("साइबर सुरक्षा", "धोखाधड़ी पहचानें और निजी जानकारी सुरक्षित रखें."),
            ],
            "quiz": [
                ("OTP किसके साथ साझा करना चाहिए?", "किसी के साथ नहीं", "दोस्तों के साथ", "सोशल मीडिया पर", "A"),
                ("सुरक्षित वेबसाइट की पहचान क्या है?", "केवल रंगीन डिजाइन", "https और ताला चिन्ह", "बहुत सारे विज्ञापन", "B"),
            ],
        },
        {
            "title": "Alfabetizacion Digital",
            "language": "Spanish",
            "level": "Beginner",
            "duration": "4 hours",
            "description": "Aprende habilidades digitales basicas para comunicacion, seguridad y servicios en linea.",
            "modules": [
                ("Dispositivos", "Configura y usa telefonos y computadoras de forma segura."),
                ("Internet", "Busca informacion, usa correo y completa formularios."),
                ("Seguridad", "Protege contrasenas, datos personales y cuentas."),
            ],
            "quiz": [
                ("Que indica una pagina segura?", "https", "Muchas ventanas", "Texto grande", "A"),
                ("Que es phishing?", "Un juego", "Un intento de robar datos", "Una actualizacion normal", "B"),
            ],
        },
    ]
    db.session.add(admin)
    for data in courses_data:
        course = Course(
            title=data["title"],
            language=data["language"],
            level=data["level"],
            duration=data["duration"],
            description=data["description"],
        )
        db.session.add(course)
        db.session.flush()
        for index, module_data in enumerate(data["modules"], start=1):
            db.session.add(Module(course_id=course.id, title=module_data[0], content=module_data[1], sort_order=index))
        for quiz_item in data["quiz"]:
            db.session.add(
                QuizQuestion(
                    course_id=course.id,
                    question=quiz_item[0],
                    option_a=quiz_item[1],
                    option_b=quiz_item[2],
                    option_c=quiz_item[3],
                    correct_option=quiz_item[4],
                )
            )
    db.session.commit()


with app.app_context():
    db.create_all()
    seed_data()


if __name__ == "__main__":
    app.run(debug=True)
