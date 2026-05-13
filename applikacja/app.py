
from flask import Flask, render_template, request, redirect, session
import sqlite3
import uuid

app = Flask(__name__)
app.secret_key = "secret"

DB = "app.db"

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init():
    conn = db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users(
        id TEXT PRIMARY KEY,
        email TEXT,
        password TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS surveys(
        id TEXT PRIMARY KEY,
        title TEXT,
        owner TEXT,
        published INTEGER DEFAULT 0
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS questions(
        id TEXT PRIMARY KEY,
        survey_id TEXT,
        text TEXT,
        type TEXT,
        options TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS answers(
        id TEXT PRIMARY KEY,
        question_id TEXT,
        user_id TEXT,
        answer TEXT
    )''')

    conn.commit()
    conn.close()

init()

@app.route("/")
def index():
    conn = db()
    surveys = conn.execute("SELECT * FROM surveys WHERE published=1").fetchall()
    return render_template("index.html", surveys=surveys, user_id=session.get("user"))

@app.route("/register", methods=["POST"])
def register():
    conn = db()
    uid = str(uuid.uuid4())
    conn.execute("INSERT INTO users VALUES (?,?,?)",
                 (uid, request.form["email"], request.form["password"]))
    conn.commit()
    session["user"] = uid
    return redirect("/")

@app.route("/login", methods=["POST"])
def login():
    conn = db()
    user = conn.execute("SELECT * FROM users WHERE email=? AND password=?",
                        (request.form["email"], request.form["password"])).fetchone()
    if user:
        session["user"] = user["id"]
    return redirect("/")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/create_survey_start", methods=["POST"])
def create():
    conn = db()
    sid = str(uuid.uuid4())
    conn.execute("INSERT INTO surveys(id,title,owner) VALUES (?,?,?)",
                 (sid, request.form["title"], session.get("user")))
    conn.commit()
    return redirect(f"/edit/{sid}")

@app.route("/edit/<sid>")
def edit(sid):
    conn = db()
    survey = conn.execute("SELECT * FROM surveys WHERE id=?", (sid,)).fetchone()
    questions = conn.execute("SELECT * FROM questions WHERE survey_id=?", (sid,)).fetchall()
    return render_template("edit_survey.html", survey=survey, questions=questions)

@app.route("/add_question/<sid>", methods=["POST"])
def add_question(sid):
    conn = db()
    qid = str(uuid.uuid4())

    qtype = request.form.get("type","single")
    text = request.form["question_text"]
    options = request.form.get("options","")

    conn.execute("INSERT INTO questions VALUES (?,?,?,?,?)",
                 (qid, sid, text, qtype, options))
    conn.commit()
    return redirect(f"/edit/{sid}")

@app.route("/publish_survey/<sid>", methods=["POST"])
def publish(sid):
    conn = db()
    conn.execute("UPDATE surveys SET published=1 WHERE id=?", (sid,))
    conn.commit()
    return redirect("/")

@app.route("/survey/<sid>")
def survey(sid):
    conn = db()
    survey = conn.execute("SELECT * FROM surveys WHERE id=?", (sid,)).fetchone()
    questions = conn.execute("SELECT * FROM questions WHERE survey_id=?", (sid,)).fetchall()
    return render_template("survey.html", survey=survey, questions=questions)

@app.route("/submit_survey/<sid>", methods=["POST"])
def submit(sid):
    conn = db()

    for key in request.form:

        vals = request.form.getlist(key)

        answer = ", ".join(vals)

        conn.execute(
            "INSERT INTO answers VALUES (?,?,?,?)",
            (
                str(uuid.uuid4()),
                key,
                session.get("user"),
                answer
            )
        )

    conn.commit()

    return redirect("/")

@app.route("/results/<sid>")
def results(sid):
    conn = db()
    qs = conn.execute("SELECT * FROM questions WHERE survey_id=?", (sid,)).fetchall()
    result = []
    for q in qs:
        ans = conn.execute("SELECT * FROM answers WHERE question_id=?", (q["id"],)).fetchall()
        result.append({"question": q["text"], "answers": ans})
    return render_template("results.html", results=result)

if __name__ == "__main__":
    app.run(debug=True)
