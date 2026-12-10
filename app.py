"""
app.py
------
Pariksha website (Flask).

The web pages only show things. All the real work is done by
the same classes the console uses: models.py, storage.py, analysis.py

Run:   python app.py      then open   http://127.0.0.1:5000
"""

import os
import time

from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file, abort

import storage
import analysis
from exceptions import ParikshaError, InvalidInputError
from models import Student, QuizSession, MCQQuestion, TrueFalseQuestion
from utils import format_seconds, grade_for, LETTERS


app = Flask(__name__)
app.secret_key = "pariksha-cse101-demo-key"

# lets templates write  {{ seconds | duration }}
app.jinja_env.filters["duration"] = format_seconds

# load the questions once when the app starts
bank = storage.load_bank()



@app.context_processor
def common_values():
    """Values that every page can use."""
    return {"LETTERS": LETTERS, "nav": request.endpoint}



# ============================================================
#  Home page
# ============================================================

@app.route("/")
def home():

    rows = storage.read_results()

    scores = []
    for row in rows:
        if row["score_pct"] != "":
            scores.append(float(row["score_pct"]))

    if scores:
        average = round(sum(scores) / len(scores), 1)
    else:
        average = 0

    stats = {
        "questions": len(bank),
        "topics": len(bank.topics()),
        "attempts": len(rows),
        "average": average,
    }

    return render_template("home.html",
                           stats=stats,
                           topics=bank.topics(),
                           topic_counts=bank.topic_counts(),
                           last=session.get("student", {}))



@app.route("/start", methods=["POST"])
def start():

    try:
        student = Student(request.form.get("name", ""), request.form.get("roll_no", ""))

        topic = request.form.get("topic", "Mixed")
        count = int(request.form.get("count", "10"))

        questions = bank.pick(topic, count)

    except (ParikshaError, ValueError) as error:
        flash(str(error), "error")
        return redirect(url_for("home"))


    # remember the student and the chosen questions
    session["student"] = {"name": student.name, "roll_no": student.roll_no}

    session["quiz"] = {
        "topic": topic,
        "ids": [q.qid for q in questions],
        "started": time.time(),
    }

    return redirect(url_for("quiz"))



# ============================================================
#  Quiz page
# ============================================================

@app.route("/quiz")
def quiz():

    data = session.get("quiz")

    if not data:
        return redirect(url_for("home"))

    # public_dict() does NOT contain the correct answer
    questions = [bank.get(qid).public_dict() for qid in data["ids"]]

    return render_template("quiz.html",
                           questions=questions,
                           topic=data["topic"],
                           student=session["student"])



@app.route("/submit", methods=["POST"])
def submit():

    data = session.pop("quiz", None)

    if not data:
        return redirect(url_for("home"))


    # rebuild the quiz from the saved question ids
    info = session["student"]
    student = Student(info["name"], info["roll_no"])

    questions = [bank.get(qid) for qid in data["ids"]]

    quiz_session = QuizSession(student, questions, data["topic"])


    # save every answer the student chose
    for qid in data["ids"]:

        raw = request.form.get(f"q{qid}", "")

        try:
            if raw.isdigit():
                quiz_session.record_answer(qid, int(raw))
            else:
                quiz_session.record_answer(qid, None)
        except ParikshaError:
            quiz_session.record_answer(qid, None)      # a bad answer counts as skipped


    # time taken (sent by the page's timer)
    try:
        seconds = float(request.form.get("time_taken", ""))
    except ValueError:
        seconds = time.time() - data["started"]


    result = quiz_session.finish(seconds)
    storage.save_result(result)

    return redirect(url_for("result", attempt_id=result.attempt_id))



# ============================================================
#  Result page
# ============================================================

@app.route("/result/<attempt_id>")
def result(attempt_id):

    row, answers = storage.find_attempt(attempt_id)

    if row is None:
        abort(404)


    # one review item per question
    review = []

    for answer in answers:

        question = bank.get(int(answer["question_id"]))

        if answer["given"] == "":
            given = None
        else:
            given = int(answer["given"])

        review.append({
            "q": question,
            "given": given,
            "correct": question.correct_index(),
            "ok": answer["is_correct"] == "1",
        })


    # correct answers per topic:  {topic: (correct, total)}
    per_topic = {}

    for item in review:

        topic = item["q"].topic
        correct, total = per_topic.get(topic, (0, 0))

        if item["ok"]:
            correct = correct + 1

        per_topic[topic] = (correct, total + 1)


    score = float(row["score_pct"])

    return render_template("result.html",
                           row=row,
                           review=review,
                           score=score,
                           grade=grade_for(score),
                           per_topic=per_topic)



# ============================================================
#  Leaderboard page
# ============================================================

@app.route("/leaderboard")
def leaderboard():

    topic = request.args.get("topic", "All")

    results, answers = analysis.load_data()
    results, answers, report = analysis.clean(results, answers)

    # Pandas filter
    if topic != "All":
        results = results[results["topic"] == topic]

    if len(results) > 0:
        ranks = analysis.rank_list(results, top=25).to_dict("records")
    else:
        ranks = []

    return render_template("leaderboard.html",
                           ranks=ranks,
                           topic=topic,
                           topics=["All"] + bank.topics() + ["Mixed"])



# ============================================================
#  Analytics page
# ============================================================

@app.route("/analytics")
def analytics():

    output = analysis.run_full_analysis(bank)

    return render_template("analytics.html",
                           out=output,
                           topics=output["topics"].to_dict("records"),
                           hardest=output["hardest"].to_dict("records"),
                           version=int(time.time()))



@app.route("/insights.txt")
def insights_file():

    if not os.path.exists(analysis.INSIGHTS_FILE):
        analysis.run_full_analysis(bank)

    return send_file(analysis.INSIGHTS_FILE, mimetype="text/plain")



# ============================================================
#  Question bank page
# ============================================================

@app.route("/bank")
def question_bank():

    keyword = request.args.get("q", "").strip()
    topic = request.args.get("topic", "All")

    if keyword:
        questions = bank.search(keyword)
    else:
        questions = bank.all()

    if topic != "All":
        questions = [q for q in questions if q.topic == topic]

    questions.sort(key=lambda q: q.qid)

    return render_template("bank.html",
                           questions=questions,
                           keyword=keyword,
                           topic=topic,
                           topics=bank.topics(),
                           counts=bank.topic_counts(),
                           total=len(bank))



@app.route("/bank/add", methods=["POST"])
def add_question():

    form = request.form
    topic = form.get("topic", "")

    try:

        if topic not in bank.topics():
            raise InvalidInputError("Please pick a topic.")

        qid = bank.next_id(topic)
        text = form.get("text", "")
        difficulty = form.get("difficulty", "medium")
        explanation = form.get("explanation", "").strip()


        if form.get("qtype") == "tf":

            answer = form.get("tf_answer") == "true"
            question = TrueFalseQuestion(qid, text, topic, difficulty, answer, explanation)

        else:

            options = []
            for i in range(4):
                option = form.get(f"opt{i}", "").strip()
                if option:
                    options.append(option)

            answer = int(form.get("answer", "0"))
            question = MCQQuestion(qid, text, topic, difficulty, options, answer, explanation)


        bank.add(question)
        storage.save_bank(bank)

        flash(f"Question {qid} added to {topic}.", "success")

    except (ParikshaError, ValueError) as error:
        flash(f"Not saved: {error}", "error")

    return redirect(url_for("question_bank", topic=topic or "All"))



@app.errorhandler(404)
def not_found(error):
    return render_template("base.html", missing=True), 404



if __name__ == "__main__":
    print("Pariksha is running at http://127.0.0.1:5000")
    app.run(debug=True)
