"""
analysis.py
-----------
Data analysis of the quiz results.   (Unit 4)

    Step 1.  Load the CSV files with Pandas
    Step 2.  Clean the data (duplicates, missing values)
    Step 3.  Filter and group
    Step 4.  Statistics with NumPy
    Step 5.  Draw 4 charts with Matplotlib and Seaborn
    Step 6.  Write a short insights summary to a text file
"""

import os

import matplotlib
matplotlib.use("Agg")           # save charts as image files, no window needed

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import storage


# ---------- where the output goes ----------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHART_DIR = os.path.join(BASE_DIR, "static", "charts")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
INSIGHTS_FILE = os.path.join(REPORT_DIR, "insights.txt")


# ---------- colours (same as the website) ----------

INK = "#1d2433"
SAFFRON = "#e07a1f"
PAPER = "#fbf8f1"
GREY = "#8a8172"



# ============================================================
#  Step 1.  Load
# ============================================================

def load_data():
    results = pd.read_csv(storage.RESULTS_FILE)
    answers = pd.read_csv(storage.ANSWERS_FILE)
    return results, answers



# ============================================================
#  Step 2.  Clean
# ============================================================

def clean(results, answers):
    """
    Remove duplicate rows and fill missing values.
    Returns the clean tables and a small report of what was fixed.
    """

    report = {}
    report["raw_attempts"] = len(results)


    # --- 1. remove duplicate rows ---

    report["duplicate_attempts"] = int(results.duplicated().sum())
    report["duplicate_answers"] = int(answers.duplicated().sum())

    results = results.drop_duplicates().copy()
    answers = answers.drop_duplicates().copy()


    # --- 2. make sure dates and numbers have the right type ---

    results["timestamp"] = pd.to_datetime(results["timestamp"], errors="coerce")

    number_columns = ["total", "correct", "wrong", "skipped", "score_pct", "time_taken_sec"]

    for column in number_columns:
        results[column] = pd.to_numeric(results[column], errors="coerce")


    # --- 3. missing name: take it from another row with the same roll number ---

    report["missing_names"] = int(results["name"].isna().sum())

    rows_with_name = results.dropna(subset=["name"])
    name_of_roll = rows_with_name.groupby("roll_no")["name"].first()

    results["name"] = results["name"].fillna(results["roll_no"].map(name_of_roll))
    results["name"] = results["name"].fillna("Unknown")


    # --- 4. missing time: median seconds per question x number of questions ---

    report["missing_times"] = int(results["time_taken_sec"].isna().sum())

    seconds_per_question = (results["time_taken_sec"] / results["total"]).median()
    estimated_time = (results["total"] * seconds_per_question).round(1)

    results["time_taken_sec"] = results["time_taken_sec"].fillna(estimated_time)


    # --- 5. answers: is_correct must be 0 or 1 ---

    answers["is_correct"] = pd.to_numeric(answers["is_correct"], errors="coerce")
    answers["is_correct"] = answers["is_correct"].fillna(0).astype(int)


    report["clean_attempts"] = len(results)

    return results, answers, report



# ============================================================
#  Step 3.  Filter and group
# ============================================================

def topic_accuracy(answers):
    """Percentage of correct answers for each topic. Weakest topic first."""

    table = answers.groupby("topic")["is_correct"].mean().reset_index()

    table.columns = ["topic", "accuracy"]
    table["accuracy"] = (table["accuracy"] * 100).round(1)

    return table.sort_values("accuracy")



def topic_difficulty_matrix(answers):
    """Table of accuracy: one row per topic, one column per difficulty."""

    matrix = answers.pivot_table(index="topic",
                                 columns="difficulty",
                                 values="is_correct",
                                 aggfunc="mean")

    matrix = (matrix * 100).round(1)

    return matrix[["easy", "medium", "hard"]]



def rank_list(results, top=None):
    """Best attempt of every student. Ranked by score, then by speed."""

    ranked = results.sort_values(["score_pct", "time_taken_sec"],
                                 ascending=[False, True])

    # keep only the best attempt of each student
    best = ranked.drop_duplicates(subset="roll_no").copy()

    # how many attempts each student made
    attempts = results.groupby("roll_no").size()
    best["attempts"] = best["roll_no"].map(attempts)

    best = best.reset_index(drop=True)
    best.insert(0, "rank", range(1, len(best) + 1))

    if top:
        return best.head(top)

    return best



def hardest_questions(answers, bank, how_many=5):
    """Questions with the lowest percentage of correct answers."""

    stats = answers.groupby("question_id")["is_correct"].agg(["mean", "count"]).reset_index()
    stats.columns = ["question_id", "accuracy", "attempts"]

    stats = stats[stats["attempts"] >= 5]             # ignore rarely-asked questions
    stats["accuracy"] = (stats["accuracy"] * 100).round(1)
    stats = stats.sort_values("accuracy").head(how_many)

    texts = []
    topics = []

    for qid in stats["question_id"]:
        question = bank.get(qid)
        texts.append(question.text)
        topics.append(question.topic)

    stats["text"] = texts
    stats["topic"] = topics

    return stats



def daily_trend(results):
    """Average score of each day, and a 7-day moving average."""

    daily = results.set_index("timestamp")["score_pct"].resample("D").mean().dropna()
    rolling = daily.rolling(7, min_periods=1).mean()

    return daily, rolling



# ============================================================
#  Step 4.  NumPy statistics
# ============================================================

def numpy_stats(results):

    scores = results["score_pct"].to_numpy()
    times = results["time_taken_sec"].to_numpy()
    totals = results["total"].to_numpy()

    seconds_per_question = times / totals

    stats = {
        "attempts": len(scores),
        "mean": np.mean(scores),
        "median": np.median(scores),
        "std": np.std(scores),
        "p25": np.percentile(scores, 25),
        "p75": np.percentile(scores, 75),
        "pass_rate": np.mean(scores >= 40) * 100,
        "avg_sec_per_q": np.mean(seconds_per_question),
        "time_score_corr": np.corrcoef(seconds_per_question, scores)[0, 1],
    }

    return stats



# ============================================================
#  Step 5.  Charts
# ============================================================

def set_chart_style():
    sns.set_theme(style="whitegrid")

    plt.rcParams["figure.facecolor"] = PAPER
    plt.rcParams["axes.facecolor"] = PAPER
    plt.rcParams["axes.titleweight"] = "bold"
    plt.rcParams["axes.titlelocation"] = "left"



def save_chart(fig, file_name):
    os.makedirs(CHART_DIR, exist_ok=True)

    fig.tight_layout()
    fig.savefig(os.path.join(CHART_DIR, file_name), dpi=130)
    plt.close(fig)

    return file_name



def chart_score_distribution(results, stats):
    """Chart 1: histogram of scores."""

    fig, ax = plt.subplots(figsize=(7, 4))

    sns.histplot(results["score_pct"], bins=range(0, 110, 10),
                 color=INK, edgecolor=PAPER, ax=ax)

    ax.axvline(stats["mean"], color=SAFFRON, linewidth=2.5, linestyle="--")

    ax.text(0.02, 0.95, f"mean {stats['mean']:.1f}%",
            transform=ax.transAxes, color=SAFFRON, fontweight="bold", va="top")

    ax.set_title("Score distribution")
    ax.set_xlabel("Score (%)")
    ax.set_ylabel("Number of attempts")

    return save_chart(fig, "score_distribution.png")



def chart_topic_accuracy(topic_table):
    """Chart 2: bar chart of topic accuracy. Weakest topic in orange."""

    fig, ax = plt.subplots(figsize=(7, 4))

    colours = [INK] * len(topic_table)
    colours[0] = SAFFRON                          # first row = weakest topic

    ax.barh(topic_table["topic"], topic_table["accuracy"], color=colours, height=0.6)

    for position, value in enumerate(topic_table["accuracy"]):
        ax.text(value + 1, position, f"{value:.0f}%", va="center")

    ax.set_xlim(0, 105)
    ax.set_title("Topic-wise accuracy (weakest highlighted)")
    ax.set_xlabel("% answers correct")

    return save_chart(fig, "topic_accuracy.png")



def chart_difficulty_heatmap(matrix):
    """Chart 3: heatmap of topic x difficulty."""

    fig, ax = plt.subplots(figsize=(7, 4))

    sns.heatmap(matrix, annot=True, fmt=".0f", cmap="RdYlGn",
                vmin=20, vmax=100, linewidths=2, ax=ax,
                cbar_kws={"label": "% correct"})

    ax.set_title("Accuracy by topic and difficulty")
    ax.set_xlabel("")
    ax.set_ylabel("")

    return save_chart(fig, "difficulty_heatmap.png")



def chart_daily_trend(daily, rolling):
    """Chart 4: line chart of the class average over time."""

    fig, ax = plt.subplots(figsize=(7, 4))

    ax.plot(daily.index, daily.values, "o", color=GREY, alpha=0.6, label="Daily average")
    ax.plot(rolling.index, rolling.values, color=SAFFRON, linewidth=2.8, label="7-day average")

    ax.set_ylim(0, 100)
    ax.set_title("Class average over time")
    ax.set_ylabel("Score (%)")
    ax.legend(loc="lower right")

    fig.autofmt_xdate()

    return save_chart(fig, "daily_trend.png")



# ============================================================
#  Step 6.  Insights text file
# ============================================================

def write_insights(report, stats, topics, hardest, ranks):

    weakest = topics.iloc[0]
    strongest = topics.iloc[-1]

    lines = []

    lines.append("PARIKSHA - INSIGHTS SUMMARY")
    lines.append("=" * 40)
    lines.append(f"Attempts analysed : {stats['attempts']}  (from {report['raw_attempts']} raw rows)")
    lines.append(f"Cleaning          : removed {report['duplicate_attempts']} duplicate attempts "
                 f"and {report['duplicate_answers']} duplicate answers;")
    lines.append(f"                    filled {report['missing_names']} missing names "
                 f"and {report['missing_times']} missing times.")
    lines.append("")
    lines.append(f"Average score     : {stats['mean']:.1f}%   (median {stats['median']:.1f}%, std {stats['std']:.1f})")
    lines.append(f"Middle 50%        : {stats['p25']:.0f}% to {stats['p75']:.0f}%")
    lines.append(f"Pass rate (>=40%) : {stats['pass_rate']:.1f}%")
    lines.append(f"Avg time/question : {stats['avg_sec_per_q']:.1f} seconds")
    lines.append(f"Time vs score     : correlation {stats['time_score_corr']:+.2f}")
    lines.append("")
    lines.append(f"Weakest topic     : {weakest['topic']} ({weakest['accuracy']:.1f}% correct)")
    lines.append(f"Strongest topic   : {strongest['topic']} ({strongest['accuracy']:.1f}% correct)")
    lines.append("")
    lines.append("Hardest questions:")

    for _, row in hardest.iterrows():
        lines.append(f"  Q{row['question_id']}  {row['accuracy']:.0f}% correct  [{row['topic']}] {row['text']}")

    lines.append("")
    lines.append("Top 5 students (best attempt):")

    for _, row in ranks.head(5).iterrows():
        lines.append(f"  {row['rank']}. {row['name']:<20} {row['score_pct']:.1f}%  ({row['topic']})")

    lines.append("")
    lines.append(f"Advice: revise '{weakest['topic']}' first, especially its hard questions.")

    text = "\n".join(lines)

    os.makedirs(REPORT_DIR, exist_ok=True)

    with open(INSIGHTS_FILE, "w", encoding="utf-8") as file:
        file.write(text + "\n")

    return text



# ============================================================
#  Run every step
# ============================================================

def run_full_analysis(bank=None):

    if bank is None:
        bank = storage.load_bank()

    # steps 1 and 2
    raw_results, raw_answers = load_data()
    results, answers, report = clean(raw_results, raw_answers)

    # steps 3 and 4
    stats = numpy_stats(results)
    topics = topic_accuracy(answers)
    matrix = topic_difficulty_matrix(answers)
    ranks = rank_list(results)
    hardest = hardest_questions(answers, bank)
    daily, rolling = daily_trend(results)

    # step 5
    set_chart_style()

    charts = [
        ("Score distribution", chart_score_distribution(results, stats)),
        ("Topic-wise accuracy", chart_topic_accuracy(topics)),
        ("Topic x difficulty", chart_difficulty_heatmap(matrix)),
        ("Trend over time", chart_daily_trend(daily, rolling)),
    ]

    # step 6
    insights = write_insights(report, stats, topics, hardest, ranks)

    return {
        "report": report,
        "stats": stats,
        "topics": topics,
        "ranks": ranks,
        "hardest": hardest,
        "charts": charts,
        "insights": insights,
    }



if __name__ == "__main__":

    output = run_full_analysis()

    print(output["insights"])
    print()
    print("Charts saved in:", CHART_DIR)
