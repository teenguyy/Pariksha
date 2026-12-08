"""
analysis.py  -  Data processing and charts  (Unit 4)

Steps:  load CSV with Pandas  ->  clean (missing values, duplicates)
        ->  filter and group  ->  NumPy statistics  ->  4 charts  ->  insights.txt
"""

import os

import matplotlib
matplotlib.use("Agg")                     # draw charts to files, no window needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import storage

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHART_DIR = os.path.join(BASE_DIR, "static", "charts")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
INSIGHTS_FILE = os.path.join(REPORT_DIR, "insights.txt")

# colours shared with the web UI
INK, SAFFRON, TEAL, RED, PAPER, MUTED = "#1d2433", "#e07a1f", "#1f7a6d", "#c2413b", "#fbf8f1", "#8a8172"
DIFFICULTY_ORDER = ["easy", "medium", "hard"]


# =============================================================================
# 1. Load
# =============================================================================
def load_data():
    results = pd.read_csv(storage.RESULTS_FILE)
    answers = pd.read_csv(storage.ANSWERS_FILE)
    return results, answers


# =============================================================================
# 2. Clean
# =============================================================================
def clean(results, answers):
    """Remove duplicates and fill missing values. Returns (results, answers, report)."""
    report = {"raw_attempts": len(results), "raw_answers": len(answers)}

    # duplicates
    report["duplicate_attempts"] = int(results.duplicated().sum())
    report["duplicate_answers"] = int(answers.duplicated().sum())
    results = results.drop_duplicates().copy()
    answers = answers.drop_duplicates().copy()

    # types
    results["timestamp"] = pd.to_datetime(results["timestamp"], errors="coerce")
    for col in ["total", "correct", "wrong", "skipped", "score_pct", "time_taken_sec"]:
        results[col] = pd.to_numeric(results[col], errors="coerce")

    # missing names: look the name up from another attempt with the same roll number
    report["missing_names"] = int(results["name"].isna().sum())
    known = results.dropna(subset=["name"]).groupby("roll_no")["name"].first()
    results["name"] = results["name"].fillna(results["roll_no"].map(known)).fillna("Unknown")

    # missing time: use the median seconds-per-question x number of questions
    report["missing_times"] = int(results["time_taken_sec"].isna().sum())
    per_question = (results["time_taken_sec"] / results["total"]).median()
    results["time_taken_sec"] = results["time_taken_sec"].fillna(
        (results["total"] * per_question).round(1))

    # drop rows that are still unusable
    results = results.dropna(subset=["timestamp", "score_pct"])
    answers["is_correct"] = pd.to_numeric(answers["is_correct"], errors="coerce").fillna(0).astype(int)
    answers["answered"] = answers["given"].notna()

    report["clean_attempts"] = len(results)
    report["clean_answers"] = len(answers)
    return results, answers, report


# =============================================================================
# 3. Filter and group
# =============================================================================
def topic_accuracy(answers):
    """% correct for each topic, weakest first."""
    table = (answers.groupby("topic")["is_correct"]
             .agg(accuracy="mean", attempts="count")
             .reset_index())
    table["accuracy"] = (table["accuracy"] * 100).round(1)
    return table.sort_values("accuracy")


def topic_difficulty_matrix(answers):
    pivot = answers.pivot_table(index="topic", columns="difficulty",
                                values="is_correct", aggfunc="mean") * 100
    return pivot.reindex(columns=[d for d in DIFFICULTY_ORDER if d in pivot.columns]).round(1)


def rank_list(results, top=None):
    """Best attempt of each student, ranked by score then by speed."""
    best = (results.sort_values(["score_pct", "time_taken_sec"], ascending=[False, True])
                   .drop_duplicates(subset="roll_no"))
    counts = results.groupby("roll_no").size().rename("attempts")
    best = best.join(counts, on="roll_no").reset_index(drop=True)
    best.insert(0, "rank", range(1, len(best) + 1))
    return best.head(top) if top else best


def hardest_questions(answers, bank=None, n=5, min_attempts=5):
    stats = (answers.groupby("question_id")["is_correct"]
             .agg(accuracy="mean", attempts="count").reset_index())
    stats = stats[stats["attempts"] >= min_attempts]
    stats["accuracy"] = (stats["accuracy"] * 100).round(1)
    stats = stats.sort_values("accuracy").head(n)
    if bank is not None:
        lookup = {q.qid: q for q in bank.all()}
        stats["text"] = stats["question_id"].map(lambda i: lookup[i].text if i in lookup else "?")
        stats["topic"] = stats["question_id"].map(lambda i: lookup[i].topic if i in lookup else "?")
    return stats


def daily_trend(results):
    daily = results.set_index("timestamp").resample("D")["score_pct"].mean().dropna()
    return daily, daily.rolling(7, min_periods=1).mean()


# =============================================================================
# 4. NumPy statistics
# =============================================================================
def numpy_stats(results):
    scores = results["score_pct"].to_numpy(dtype=float)
    times = results["time_taken_sec"].to_numpy(dtype=float)
    per_q = times / results["total"].to_numpy(dtype=float)
    corr = np.corrcoef(per_q, scores)[0, 1] if len(scores) > 2 else float("nan")
    return {
        "attempts": int(scores.size),
        "mean": float(np.mean(scores)),
        "median": float(np.median(scores)),
        "std": float(np.std(scores)),
        "p25": float(np.percentile(scores, 25)),
        "p75": float(np.percentile(scores, 75)),
        "max": float(np.max(scores)),
        "min": float(np.min(scores)),
        "pass_rate": float(np.mean(scores >= 40) * 100),
        "avg_sec_per_q": float(np.mean(per_q)),
        "time_score_corr": float(corr),
    }


# =============================================================================
# 5. Charts
# =============================================================================
def _style():
    sns.set_theme(style="whitegrid", font="DejaVu Sans")
    plt.rcParams.update({"figure.facecolor": PAPER, "axes.facecolor": PAPER,
                         "axes.edgecolor": "#e6dccb", "grid.color": "#ece4d4",
                         "axes.titleweight": "bold", "axes.titlesize": 13,
                         "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                         "text.color": INK, "axes.titlelocation": "left"})


def _save(fig, name):
    os.makedirs(CHART_DIR, exist_ok=True)
    path = os.path.join(CHART_DIR, name)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return name


def chart_score_distribution(results, stats):
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.histplot(results["score_pct"], bins=np.arange(0, 110, 10), color=INK, alpha=0.85,
                 edgecolor=PAPER, ax=ax)
    ax.axvline(stats["mean"], color=SAFFRON, lw=2.5, ls="--")
    ax.text(0.02, 0.95, f"mean {stats['mean']:.1f}%   median {stats['median']:.0f}%",
            transform=ax.transAxes, color=SAFFRON, fontweight="bold", va="top")
    ax.set(title="Score distribution", xlabel="Score (%)", ylabel="Number of attempts")
    return _save(fig, "score_distribution.png")


def chart_topic_accuracy(topic_table):
    fig, ax = plt.subplots(figsize=(7, 4))
    colours = [SAFFRON if i == 0 else INK for i in range(len(topic_table))]
    ax.barh(topic_table["topic"], topic_table["accuracy"], color=colours, height=0.6)
    for y, value in enumerate(topic_table["accuracy"]):
        ax.text(value + 1, y, f"{value:.0f}%", va="center", fontsize=10)
    ax.set_xlim(0, 105)
    ax.set(title="Topic-wise accuracy (weakest highlighted)", xlabel="% answers correct", ylabel="")
    return _save(fig, "topic_accuracy.png")


def chart_difficulty_heatmap(matrix):
    fig, ax = plt.subplots(figsize=(7, 4))
    cmap = sns.blend_palette(["#c2413b", "#f3d9a6", "#1f7a6d"], as_cmap=True)
    sns.heatmap(matrix, annot=True, fmt=".0f", cmap=cmap, vmin=20, vmax=100,
                linewidths=2, linecolor=PAPER, cbar_kws={"label": "% correct"}, ax=ax)
    ax.set(title="Accuracy by topic and difficulty", xlabel="", ylabel="")
    return _save(fig, "difficulty_heatmap.png")


def chart_daily_trend(daily, rolling):
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(daily.index, daily.values, "o", color=MUTED, alpha=0.55, ms=5, label="Daily average")
    ax.plot(rolling.index, rolling.values, color=SAFFRON, lw=2.8, label="7-day average")
    ax.set(title="Class average over time", ylabel="Score (%)", ylim=(0, 100))
    ax.legend(frameon=False, loc="lower right")
    fig.autofmt_xdate()
    return _save(fig, "daily_trend.png")


# =============================================================================
# 6. Insights text file
# =============================================================================
def write_insights(report, stats, topics, hardest, ranks):
    os.makedirs(REPORT_DIR, exist_ok=True)
    weakest, strongest = topics.iloc[0], topics.iloc[-1]
    lines = [
        "PARIKSHA - INSIGHTS SUMMARY",
        "=" * 40,
        f"Attempts analysed : {stats['attempts']}  (from {report['raw_attempts']} raw rows)",
        f"Cleaning          : removed {report['duplicate_attempts']} duplicate attempts and "
        f"{report['duplicate_answers']} duplicate answers; filled {report['missing_names']} missing "
        f"names and {report['missing_times']} missing times.",
        "",
        f"Average score     : {stats['mean']:.1f}%   (median {stats['median']:.1f}%, std {stats['std']:.1f})",
        f"Middle 50%        : {stats['p25']:.0f}% to {stats['p75']:.0f}%",
        f"Pass rate (>=40%) : {stats['pass_rate']:.1f}%",
        f"Avg time/question : {stats['avg_sec_per_q']:.1f} seconds",
        f"Time vs score     : correlation {stats['time_score_corr']:+.2f} "
        f"({'little' if abs(stats['time_score_corr']) < 0.3 else 'a clear'} link between speed and marks)",
        "",
        f"Weakest topic     : {weakest['topic']} ({weakest['accuracy']:.1f}% correct)",
        f"Strongest topic   : {strongest['topic']} ({strongest['accuracy']:.1f}% correct)",
        "",
        "Hardest questions:",
    ]
    for _, row in hardest.iterrows():
        lines.append(f"  Q{row['question_id']}  {row['accuracy']:.0f}% correct  [{row.get('topic', '')}] {row.get('text', '')}")
    lines += ["", "Top 5 students (best attempt):"]
    for _, row in ranks.head(5).iterrows():
        lines.append(f"  {row['rank']}. {row['name']:<20} {row['score_pct']:.1f}%  ({row['topic']})")
    lines += ["", f"Advice: revise '{weakest['topic']}' first, especially its hard questions."]
    text = "\n".join(lines)
    with open(INSIGHTS_FILE, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    return text


# =============================================================================
# Run everything
# =============================================================================
def run_full_analysis(bank=None):
    if bank is None:
        bank = storage.load_bank()
    raw_results, raw_answers = load_data()
    results, answers, report = clean(raw_results, raw_answers)
    stats = numpy_stats(results)
    topics = topic_accuracy(answers)
    matrix = topic_difficulty_matrix(answers)
    ranks = rank_list(results)
    hardest = hardest_questions(answers, bank)
    daily, rolling = daily_trend(results)

    _style()
    charts = [
        ("Score distribution", chart_score_distribution(results, stats)),
        ("Topic-wise accuracy", chart_topic_accuracy(topics)),
        ("Topic x difficulty", chart_difficulty_heatmap(matrix)),
        ("Trend over time", chart_daily_trend(daily, rolling)),
    ]
    insights = write_insights(report, stats, topics, hardest, ranks)
    return {"report": report, "stats": stats, "topics": topics, "ranks": ranks,
            "hardest": hardest, "charts": charts, "insights": insights}


if __name__ == "__main__":
    output = run_full_analysis()
    print(output["insights"])
    print(f"\nCharts saved in {CHART_DIR}")
