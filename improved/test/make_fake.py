"""Made-up Microsoft Forms exports of the survey, shaped as the paper and its questionnaire describe it.

Usage: python3 test/make_fake.py <questionnaire docx> <output folder> [seed]
Writes <output folder>/survey_export.csv, a copy of the questionnaire, and truth.json (the generator's own record of each made-up student,
for the tests). Column headers and answer labels are read from the questionnaire; none is typed here.
Group sizes follow Tables 1 and 2 of the paper (sample description). Answer shares are drawn at random: no printed result is used.
Made-up data: no number from these files says anything about the students surveyed.
"""
import csv
import json
import os
import shutil
import sys
from datetime import datetime, timedelta

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
from questionnaire import read_questionnaire  # noqa: E402

# Sample description, Tables 1 and 2 of the paper: (university, programme counts, year counts Year 0 .. Year 4+)
SAMPLE = {
    "Brunel": {"programme": {"psych": 134, "sport": 8}, "years": [0, 73, 66, 2, 1]},
    "Bangor": {"programme": {"psych": 296, "sport": 15}, "years": [1, 166, 134, 6, 4]},
}
UNI_TEXT = {
    "Brunel": ["Brunel University London", "Brunel", "brunel uni", "Brunel University", " BRUNEL "],
    "Bangor": ["Bangor University", "Bangor", "bangor uni", "Prifysgol Bangor University", "bangor university "],
}
PROG_TEXT = {
    "psych": ["Psychology", "BSc Psychology", "psychology"],
    "sport": ["Psychology (Sport, Health and Exercise)", "Sport Science", "Sports Science/Psychology"],
}
FREE = ["ChatGPT", "Grammarly", "none", "Quillbot", "I am not sure", "", ""]
META = ["ID", "Start time", "Completion time", "Email", "Name"]
TIME_FMT = "%m/%d/%y %H:%M:%S"
START = datetime(2023, 10, 3, 8, 0, 0)
SPAN_S = int((datetime(2024, 1, 15, 22, 0, 0) - START).total_seconds())


def columns(Q):
    cols = []  # (header, question number, item or None)
    for n in sorted(Q):
        q = Q[n]
        if q["statements"]:
            for i, s in enumerate(q["statements"], 1):
                cols.append((s, n, i))
        else:
            cols.append((q["text"], n, None))
    return cols


def label(Q, n, code):
    labs = Q[n]["labels"]
    return labs[len(labs) - code]


def answers(Q, rng, P, consent_all=True, consent_fail=None, blank_rate=0.0, email=None):
    """One respondent's answers as {(n, item): text}, and their record."""
    a = {}
    yes, no = Q[1]["labels"][0], Q[1]["labels"][1]
    for n in range(1, 6):
        a[(n, None)] = yes
    if consent_fail is not None:
        for n in consent_fail:
            a[(n, None)] = no
        if 5 in consent_fail:
            return a, None  # the form ends: no further answers
    a[(6, None)] = email or ""
    a[(7, None)] = ""
    a[(9, None)] = rng.choice(["Psychology", "BSc Psychology", "Psychology (Sport, Health and Exercise)"])
    a[(10, None)] = Q[10]["labels"][1]
    a[(11, None)] = rng.choice(Q[11]["labels"][1:3])
    heard = rng.choice(Q[12]["labels"], p=P["heard"])
    a[(12, None)] = heard
    a[(13, None)] = rng.choice(FREE)
    use = rng.choice(Q[14]["labels"], p=P["use"])
    a[(14, None)] = use
    is_user = use == Q[14]["labels"][0]
    if is_user:
        a[(15, None)] = rng.choice(FREE)
        a[(16, None)] = rng.choice(Q[16]["labels"])
        a[(17, None)] = rng.choice(FREE)
        for q in (18, 19):
            for i in range(1, len(Q[q]["statements"]) + 1):
                a[(q, i)] = rng.choice(Q[q]["labels"])
        a[(22, None)] = rng.choice(Q[22]["labels"])
    a[(20, None)] = rng.choice(FREE)
    a[(21, None)] = rng.choice(FREE)
    a[(23, None)] = rng.choice(Q[23]["labels"])
    a[(24, None)] = rng.choice(FREE)
    a[(25, None)] = rng.choice(FREE)
    pol = rng.choice(Q[26]["labels"], p=P["policy"])
    a[(26, None)] = pol
    if pol == Q[26]["labels"][0]:
        rd = rng.choice(Q[27]["labels"])
        a[(27, None)] = rd
        if rd != Q[27]["labels"][-1]:
            a[(28, None)] = rng.choice(Q[28]["labels"])
    a[(29, None)] = rng.choice(Q[29]["labels"])
    rec = {"use": use}
    for item, tag in ((1, "degree"), (2, "career")):
        if rng.random() < blank_rate:
            code = None
        else:
            p = P["imp_user"] if is_user else P["imp_never"]
            code = int(rng.choice([5, 4, 3, 2, 1], p=p))
            a[(30, item)] = label(Q, 30, code)
        rec[tag] = code
    a[(31, None)] = rng.choice(FREE)
    a[(32, None)] = rng.choice(FREE)
    a[(33, None)] = rng.choice(Q[33]["labels"])
    return a, rec


def make(docx, out, seed=1, blanks=True, weights=False, unread=False, double_dups=False):
    rng = np.random.default_rng(seed)
    Q = read_questionnaire(docx)
    os.makedirs(out, exist_ok=True)
    shutil.copy(docx, os.path.join(out, os.path.basename(docx)))
    P = {
        "heard": rng.dirichlet([20, 1, 1]),
        "use": rng.dirichlet([rng.uniform(4, 12), rng.uniform(2, 6), 1]),
        "policy": rng.dirichlet([2, 1, 6]),
        "imp_user": rng.dirichlet(rng.uniform(0.5, 6, 5)),
        "imp_never": rng.dirichlet(rng.uniform(0.5, 6, 5)),
    }
    blank_rate = rng.uniform(0.01, 0.05) if blanks else 0.0
    submissions = []  # (time, answers, uni text, record or None, student id or None, kind, weight)
    students = []
    sid = 0
    for uni, spec in SAMPLE.items():
        n = sum(spec["programme"].values())
        # programme and year of study as in Tables 1 and 2 (group sizes only), in random order
        progs = [p for p, k in spec["programme"].items() for _ in range(k)]
        years = [y for y, k in enumerate(spec["years"]) for _ in range(k)]
        if len(years) != n:
            sys.exit("Tables 1 and 2 disagree for %s" % uni)
        rng.shuffle(progs)
        rng.shuffle(years)
        for j in range(n):
            email = "s%04d@example.org" % sid if rng.random() < 0.6 else ""
            a, rec = answers(Q, rng, P, blank_rate=blank_rate, email=email)
            a[(9, None)] = rng.choice(PROG_TEXT[progs[j]])
            a[(11, None)] = Q[11]["labels"][years[j]]
            utext = "Uni" if (unread and rng.random() < 0.02) else rng.choice(UNI_TEXT[uni])
            rec.update({"uni": uni if utext != "Uni" else "unread", "sid": sid, "w": float(rng.uniform(0.5, 2.0))})
            t = START + timedelta(seconds=int(rng.integers(0, SPAN_S - 30 * 86400)))
            submissions.append([t, a, utext, rec, "student"])
            students.append(rec)
            sid += 1
    # rows that withhold consent: the form ends at question 5 ...
    for _ in range(int(rng.integers(10, 30))):
        fail = [5] + [n for n in (1, 2, 3, 4) if rng.random() < 0.3]
        a, _r = answers(Q, rng, P, consent_fail=fail)
        submissions.append([START + timedelta(seconds=int(rng.integers(0, SPAN_S))), a, rng.choice(UNI_TEXT["Bangor"]), None, "no_consent"])
    # ... or agree to take part but answer No to one earlier screening question (kept only under C2 = q5_only)
    partial = []
    for k in range(int(rng.integers(3, 10))):
        fail = [int(rng.integers(1, 5))]
        a, rec = answers(Q, rng, P, consent_fail=fail, blank_rate=blank_rate)
        uni = "Brunel" if rng.random() < 0.3 else "Bangor"
        rec.update({"uni": uni, "sid": "p%d" % k, "w": float(rng.uniform(0.5, 2.0))})
        partial.append(rec)
        submissions.append([START + timedelta(seconds=int(rng.integers(0, SPAN_S))), a, rng.choice(UNI_TEXT[uni]), rec, "partial"])
    # duplicate responses: later submissions with the same e-mail and new answers
    with_mail = [s for s in submissions if s[4] == "student" and s[1][(6, None)]]
    last = {}
    for _ in range(int(rng.integers(8, 25))):
        s = with_mail[int(rng.integers(0, len(with_mail)))]
        base_t = last.get(s[3]["sid"], s[0])
        if s[3]["sid"] in last and not double_dups:
            continue
        mail = s[1][(6, None)]
        mail = rng.choice([mail, mail.upper(), " " + mail + " "])
        a, rec = answers(Q, rng, P, blank_rate=blank_rate, email=mail)
        a[(9, None)], a[(11, None)] = s[1][(9, None)], s[1][(11, None)]
        rec.update({"uni": s[3]["uni"], "sid": s[3]["sid"], "w": s[3]["w"]})
        t = base_t + timedelta(seconds=int(rng.integers(600, 20 * 86400)))
        last[s[3]["sid"]] = t
        submissions.append([t, a, s[2], rec, "duplicate"])
    submissions.sort(key=lambda s: s[0])

    cols = columns(Q)
    header = META + [c[0] for c in cols] + (["w"] if weights else [])
    last_rec = {}
    with open(os.path.join(out, "survey_export.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(header)
        for i, (t, a, utext, rec, kind) in enumerate(submissions, 1):
            a[(8, None)] = "" if kind == "no_consent" else utext
            row = [i, (t - timedelta(seconds=int(rng.integers(120, 1500)))).strftime(TIME_FMT), t.strftime(TIME_FMT),
                   "anonymous", ""]
            row += [a.get((n, it), "") for _h, n, it in cols]
            if weights:
                row.append("%.6f" % (rec["w"] if rec else rng.uniform(0.5, 2.0)))
            wr.writerow(row)
            if rec is not None and kind in ("student", "duplicate"):
                last_rec[rec["sid"]] = rec
    keep_first = students
    keep_last = [last_rec[s["sid"]] for s in students]
    n_dup = sum(1 for s in submissions if s[4] == "duplicate")
    truth = {
        "rows_in_file": len(submissions),
        "after_consent": len(students) + n_dup,
        "after_consent_q5_only": len(students) + n_dup + len(partial),
        "after_duplicates": len(students),
        "after_duplicates_q5_only": len(students) + len(partial),
        "use_labels": Q[14]["labels"],
        "keep_first": keep_first,
        "keep_last": keep_last,
        "q5_only": keep_first + partial,
    }
    json.dump(truth, open(os.path.join(out, "truth.json"), "w"))
    return truth


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    make(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1)
