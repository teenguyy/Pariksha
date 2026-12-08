"""
app.py  -  Pariksha web interface (Flask)

The web pages are only the "face" of the project. All the real work is done by
the same Python classes the console uses: models.py, storage.py, analysis.py.

Run:  python app.py      then open  http://127.0.0.1:5000
"""

import os
import time

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, send_file, abort)

import storage
from exceptions import ParikshaError, InvalidInputError
from models import Student, QuizSession, MCQQuestion, TrueFalseQuestion
from utils import format_seconds, grade_for, frequency_count, LETTERS

app = Flask(__name__)
app.secret_key = os.environ.get("PARIKSHA_SECRET", "pariksha-cse101-demo-key")
app.jinja_env.filters["duration"] = format_seconds

bank = storage.load_bank()


@app.context_processor
def common():
    return {"LETTERS": LETTERS, "nav": request.endpoint}


# ------------------------------------------------------------------ home
@app.route("/")
def home():
    rows = storage.read_results()
    scores = [float(r["score_pct"]) for r in rows if r["score_pct"]]
    stats = {
        "questions": len(bank),
        "topics": len(bank.topics()),
        "attempts": len(rows),
        "average": round(sum(scores) / len(scores), 1) if scores else 0,
    }
    topic_counts = bank.topic_counts()
    return render_template("home.html", stats=stats, topics=bank.topics(),
                           topic_counts=topic_counts, last=session.get("student", {}))


@app.route("/start", methods=["POST"])
def start():
    try:
        student = Student(request.form.get("name", ""), request.form.get("roll_no", ""))
        topic = request.form.get("topic", "Mixed")
        try:
            count = int(request.form.get("count", 10))
        except ValueError:
            raise InvalidInputError("Number of questions must be a number.")
        questions = bank.pick(topic, count)
    except ParikshaError as error:
        flash(str(error), "error")
        return redirect(url_for("home"))

    session["student"] = {"name": student.name, "roll_no": student.roll_no}
    session["quiz"] = {"topic": topic, "ids": [q.qid for q in questions],
                       "started": time.time()}
    return redirect(url_for("quiz"))


# ------------------------------------------------------------------ quiz
@app.route("/quiz")
def quiz():
    data = session.get("quiz")
    if not data:
        return redirect(url_for("home"))
    questions = [bank.get(qid).public_dict() for qid in data["ids"]]
    return render_template("quiz.html", questions=questions, topic=data["topic"],
                           student=session["student"])


@app.route("/submit", methods=["POST"])
def submit():
    data = session.pop("quiz", None)
    if not data:
        return redirect(url_for("home"))
    info = session["student"]
    student = Student(info["name"], info["roll_no"])
    quiz_session = QuizSession(student, [bank.get(i) for i in data["ids"]], data["topic"])

    for qid in data["ids"]:
        raw = request.form.get(f"q{qid}", "")
        try:
            quiz_session.record_answer(qid, int(raw) if raw.isdigit() else raw)
        except ParikshaError:
            quiz_session.record_answer(qid, None)        # unreadable answer = skipped

    try:
        seconds = float(request.form.get("time_taken", ""))
    except ValueError:
        seconds = time.time() - data["started"]
    result = quiz_session.finish(seconds)
    storage.save_result(result)
    return redirect(url_for("result", attempt_id=result.attempt_id))


@app.route("/result/<attempt_id>")
def result(attempt_id):
    row, answers = storage.find_attempt(attempt_id)
    if row is None:
        abort(404)
    review = []
    for a in answers:
        q = bank.get(int(a["question_id"]))
        given = int(a["given"]) if a["given"] != "" else None
        review.append({"q": q, "given": given, "correct": q.correct_index(),
                       "ok": a["is_correct"] == "1"})
    per_topic = {}
    for item in review:
        done, total = per_topic.get(item["q"].topic, (0, 0))
        per_topic[item["q"].topic] = (done + item["ok"], total + 1)
    score = float(row["score_pct"])
    return render_template("result.html", row=row, review=review, score=score,
                           grade=grade_for(score), per_topic=per_topic)


# ------------------------------------------------------------------ leaderboard
@app.route("/leaderboard")
def leaderboard():
    import analysis
    topic = request.args.get("topic", "All")
    results, answers = analysis.load_data()
    results, _, _ = analysis.clean(results, answers)
    if topic != "All":
        results = results[results["topic"] == topic]            # Pandas filter
    ranks = analysis.rank_list(results, top=25).to_dict("records") if len(results) else []
    return render_template("leaderboard.html", ranks=ranks, topic=topic,
                           topics=["All"] + bank.topics() + ["Mixed"])


# ------------------------------------------------------------------ analytics
@app.route("/analytics")
def analytics():
    import analysis
    output = analysis.run_full_analysis(bank)
    return render_template("analytics.html", out=output,
                           topics=output["topics"].to_dict("records"),
                           hardest=output["hardest"].to_dict("records"),
                           version=int(time.time()))


@app.route("/insights.txt")
def insights_file():
    import analysis
    if not os.path.exists(analysis.INSIGHTS_FILE):
        analysis.run_full_analysis(bank)
    return send_file(analysis.INSIGHTS_FILE, mimetype="text/plain")


# ------------------------------------------------------------------ question bank
@app.route("/bank")
def question_bank():
    keyword = request.args.get("q", "").strip()
    topic = request.args.get("topic", "All")
    questions = bank.search(keyword) if keyword else bank.all()
    if topic != "All":
        questions = [q for q in questions if q.topic == topic]
    questions.sort(key=lambda q: q.qid)
    return render_template("bank.html", questions=questions, keyword=keyword, topic=topic,
                           topics=bank.topics(), counts=frequency_count(q.topic for q in bank.all()),
                           total=len(bank))


@app.route("/bank/add", methods=["POST"])
def add_question():
    form = request.form
    try:
        topic = form.get("topic", "")
        if topic not in bank.topics():
            raise InvalidInputError("Please pick a topic.")
        qid = bank.next_id(topic)
        common = dict(qid=qid, text=form.get("text", ""), topic=topic,
                      difficulty=form.get("difficulty", "medium"),
                      explanation=form.get("explanation", "").strip())
        if form.get("qtype") == "tf":
            question = TrueFalseQuestion(answer=form.get("tf_answer") == "true", **common)
        else:
            options = [form.get(f"opt{i}", "").strip() for i in range(4)]
            options = [o for o in options if o]
            try:
                answer = int(form.get("answer", ""))
            except ValueError:
                raise InvalidInputError("Choose which option is correct.")
            question = MCQQuestion(options=options, answer=answer, **common)
        bank.add(question)
        storage.save_bank(bank)
        flash(f"Question {qid} added to {topic}.", "success")
    except ParikshaError as error:
        flash(f"Not saved: {error}", "error")
    return redirect(url_for("question_bank", topic=form.get("topic", "All")))


@app.errorhandler(404)
def not_found(_):
    return render_template("base.html", missing=True), 404


if __name__ == "__main__":
    print("Pariksha is running at http://127.0.0.1:5000")
    app.run(debug=True)
