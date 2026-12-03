import csv
import io
import os
import secrets
from datetime import date, datetime, timedelta
from functools import wraps

from flask import (Flask, Response, abort, flash, redirect, render_template,
                   request, session, url_for)
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

db_url = os.environ.get("DATABASE_URL", "sqlite:///workouts.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key")
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["PERMANENT_SESSION_LIFETIME"] = 60 * 60 * 24 * 90  # stay signed in 90 days

APP_PASSWORD = os.environ.get("APP_PASSWORD", "admin123")  # change this!

db = SQLAlchemy(app)


class Workout(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exercise = db.Column(db.String(60), nullable=False)
    reps = db.Column(db.Integer, nullable=False)
    kg = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)


with app.app_context():
    db.create_all()


# ---------- helpers ----------
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


@app.before_request
def csrf_protect():
    if request.method == "POST":
        token = session.get("csrf")
        if not token or token != request.form.get("csrf"):
            abort(400, "Invalid form token. Go back and try again.")


@app.context_processor
def inject_globals():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    try:
        ver = int(max(os.path.getmtime(os.path.join(app.static_folder, f))
                      for f in ("style.css", "app.js")))
    except OSError:
        ver = 1
    return {"csrf_token": session["csrf"], "ver": ver}


def parse_form(form):
    exercise = form.get("exercise", "").strip()[:60]
    try:
        reps = int(form.get("reps", ""))
        kg = float(form.get("kg", ""))
        d = datetime.strptime(form.get("date", ""), "%Y-%m-%d").date()
    except ValueError:
        return None, "Please fill in reps, weight and date correctly."
    if not exercise:
        return None, "Enter an exercise name."
    if reps < 1:
        return None, "Reps must be 1 or more."
    if kg < 0:
        return None, "Weight can't be negative (use 0 for bodyweight)."
    return {"exercise": exercise, "reps": reps, "kg": kg, "date": d}, None


def fmt_kg(v):
    return ("%g" % v)


app.jinja_env.filters["kg"] = fmt_kg


# ---------- auth ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if secrets.compare_digest(request.form.get("password", ""), APP_PASSWORD):
            session.clear()
            session["logged_in"] = True
            session.permanent = True
            return redirect(url_for("index"))
        flash("Wrong password. Try again.", "error")
    return render_template("login.html")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- dashboard ----------
@app.get("/")
@login_required
def index():
    workouts = Workout.query.order_by(Workout.date.desc(), Workout.id.desc()).all()
    edit_id = request.args.get("edit", type=int)
    editing = db.session.get(Workout, edit_id) if edit_id else None

    # personal records: heaviest lift per exercise (only once an exercise has 2+ entries)
    best, counts = {}, {}
    for w in sorted(workouts, key=lambda x: (x.date, x.id)):
        k = w.exercise.lower()
        counts[k] = counts.get(k, 0) + 1
        if k not in best or w.kg > best[k].kg:
            best[k] = w
    pr_ids = {w.id for k, w in best.items() if counts[k] > 1 and w.kg > 0}
    bests = sorted(best.values(), key=lambda w: -w.kg)[:5]
    top_kg = max([w.kg for w in bests] + [1])

    groups = []
    for w in workouts:
        if not groups or groups[-1]["date"] != w.date:
            groups.append({"date": w.date, "items": [], "volume": 0})
        groups[-1]["items"].append(w)
        groups[-1]["volume"] += w.reps * w.kg
    for g in groups:
        g["volume"] = round(g["volume"])

    by_date = {g["date"]: g["volume"] for g in groups}
    week = []
    for i in range(6, -1, -1):
        d = date.today() - timedelta(days=i)
        week.append({"label": d.strftime("%a"), "volume": by_date.get(d, 0), "today": i == 0})
    peak = max([x["volume"] for x in week] + [1])
    for x in week:
        x["pct"] = max(round(x["volume"] / peak * 100), 6) if x["volume"] else 2

    exercises = sorted({w.exercise for w in workouts}, key=str.lower)

    return render_template(
        "index.html", groups=groups, editing=editing, today=date.today().isoformat(),
        count=len(workouts), total_reps=sum(w.reps for w in workouts),
        volume=round(sum(w.reps * w.kg for w in workouts)), days=len(groups),
        week=week, week_total=sum(x["volume"] for x in week),
        bests=bests, top_kg=top_kg, pr_ids=pr_ids, exercises=exercises)


@app.get("/export.csv")
@login_required
def export_csv():
    rows = Workout.query.order_by(Workout.date, Workout.id).all()
    buf = io.StringIO()
    wr = csv.writer(buf)
    wr.writerow(["date", "exercise", "reps", "kg", "volume_kg"])
    for w in rows:
        wr.writerow([w.date.isoformat(), w.exercise, w.reps, fmt_kg(w.kg), fmt_kg(w.reps * w.kg)])
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=workouts.csv"})


@app.post("/add")
@login_required
def add():
    data, error = parse_form(request.form)
    if error:
        flash(error, "error")
    else:
        db.session.add(Workout(**data))
        db.session.commit()
        flash("Workout added.", "ok")
    return redirect(url_for("index"))


@app.post("/edit/<int:wid>")
@login_required
def edit(wid):
    w = db.get_or_404(Workout, wid)
    data, error = parse_form(request.form)
    if error:
        flash(error, "error")
        return redirect(url_for("index", edit=wid))
    for k, v in data.items():
        setattr(w, k, v)
    db.session.commit()
    flash("Workout updated.", "ok")
    return redirect(url_for("index"))


@app.post("/delete/<int:wid>")
@login_required
def delete(wid):
    w = db.get_or_404(Workout, wid)
    db.session.delete(w)
    db.session.commit()
    flash("Workout deleted.", "ok")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
