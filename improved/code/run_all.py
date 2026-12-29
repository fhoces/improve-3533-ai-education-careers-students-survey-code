"""From a Microsoft Forms export of the survey of Thomson, Pickard-Jones, Baines and Otermans (2024) to the share of students who say
that knowing how to use AI ethically will be very or quite important in their future career (section 3.1.3 of the paper), with its two
parts, the same share for the degree item of the same question, and the Welch test of users against never-users.

Usage: python3 code/run_all.py <inputs folder> [<output folder>] [--settings <file>]
The inputs folder holds the survey export (CSV, one header row) and the questionnaire Data_Sheet_1.docx, both named in settings.json.
Question wordings and answer labels are read from the questionnaire at run time. Every open choice is a switch in settings.json; the
output choices.tsv gives its place in the paper.
Our code, never run on the authors' data: the answers are not public.
"""
import csv
import json
import math
import os
import sys
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from questionnaire import read_questionnaire, item_text, norm  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

CHOICES = [
    ("C1_columns_by_name", "columns found by the wording read from the questionnaire, unless named here",
     "Section 2.1 (Microsoft Forms); Appendix A"),
    ("C2_consent", "rows kept when all five screening questions are answered with the first label (Yes)",
     "Section 2.1: 45 removed 'for withholding consent or providing duplicate responses'"),
    ("C3_dup_key_question", "duplicates found by the e-mail answer (question 6), lowercased; blank never a duplicate",
     "Section 2.1; the rule for duplicates is not stated"),
    ("C3_keep", "the first submission by completion time is kept", "Section 2.1; not stated"),
    ("C4_top_codes", "labels coded 5 (first printed) to 1 (last printed); very or quite important = codes 5 and 4",
     "Section 2.3 (coding 1 to 5, 5 the most); Appendix A question 30"),
    ("C5_base", "all kept students; a blank counts as not important",
     "Section 3.1.3: 140/453 = 30.9 and 163/453 = 36.0 (arithmetic on printed numbers)"),
    ("C6_universities", "both universities pooled in one share; no share by university is written (the paper prints none in its text)",
     "Section 3.1.3 speaks of 'students'; Tables 1 and 2"),
    ("C7_weights", "no weights", "Not named anywhere in the paper"),
    ("C9_use_question", "Welch test, question 14 'Yes' against 'No'; 'Not sure' and blanks left out",
     "Section 3.1.3, last paragraph: 'had used' against 'had never used'; fractional df"),
    ("C9_d", "Cohen's d with the pooled standard deviation", "Section 3.1.3; not stated (SPSS 27 and later use the pooled SD)"),
    ("C10_decimals", "shares rounded half up to one decimal, as printed", "Section 3.1.3"),
]


def stop(msg):
    sys.exit("STOP: " + msg)


def round_half_up(x, nd):
    q = Decimal(1).scaleb(-nd)
    return float(Decimal(repr(x)).quantize(q, rounding=ROUND_HALF_UP))


def read_export(path):
    if not os.path.exists(path):
        stop("survey export not found: " + path)
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        rows = list(rd)
        names = rd.fieldnames or []
    if not rows:
        stop("survey export has no data rows")
    return names, rows


def find_column(names, Q, S, number, item=None):
    key = "q%d" % number if item is None else "q%d.%d" % (number, item)
    given = S.get("C1_columns_by_name", {}).get(key)
    if given:
        if given not in names:
            stop("column %r (set for %s) missing from the export" % (given, key))
        return given
    want = norm(item_text(Q, number, item))
    hits = [h for h in names if want in norm(h)]
    if len(hits) != 1:
        stop("%d columns of the export carry the wording of %s (need exactly one); name it in C1_columns_by_name"
             % (len(hits), key))
    return hits[0]


def parse_time(v, fmt, rid):
    try:
        return datetime.strptime(v.strip(), fmt)
    except ValueError:
        stop("completion time %r of row %s does not read with %s" % (v, rid, fmt))


def select_students(rows, names, Q, S):
    """Steps a and b of section 2.1: consent (C2), then one row per student (C3)."""
    M = S["meta_columns"]
    for c in M.values():
        if c not in names:
            stop("column %s missing from the export" % c)
    flow = {"rows_in_file": len(rows)}
    yes = {n: Q[n]["labels"][S["C2_yes_label_index"]] for n in S["C2_consent_questions"]}
    ccol = {n: find_column(names, Q, S, n) for n in S["C2_consent_questions"]}
    if S["C2_consent"] == "all_five":
        consent = [r for r in rows if all(r[ccol[n]].strip() == yes[n] for n in S["C2_consent_questions"])]
    elif S["C2_consent"] == "q5_only":
        a = S["C2_agree_question"]
        consent = [r for r in rows if r[ccol[a]].strip() == yes[a]]
    else:
        stop("C2_consent must be all_five or q5_only")
    flow["after_consent"] = len(consent)

    kcol = find_column(names, Q, S, S["C3_dup_key_question"])
    order = sorted(consent, key=lambda r: (parse_time(r[M["completion"]], S["time_format"], r[M["id"]]), int(r[M["id"]])))
    if S["C3_keep"] == "last":
        order = order[::-1]
    elif S["C3_keep"] != "first":
        stop("C3_keep must be first or last")
    seen = set()
    kept = []
    for r in order:
        k = r[kcol].strip().lower()
        if k and k in seen:
            continue
        if k:
            seen.add(k)
        kept.append(r)
    kept.sort(key=lambda r: int(r[M["id"]]))
    flow["after_duplicates"] = len(kept)
    return kept, flow


def code_item(rows, col, labels):
    """Labels in their printed order (most to least) get codes len..1 (section 2.3). Blank: None."""
    k = len(labels)
    codes = {lab: k - i for i, lab in enumerate(labels)}
    out = []
    for r in rows:
        v = r[col].strip()
        if v == "":
            out.append(None)
        elif v in codes:
            out.append(codes[v])
        else:
            stop("answer %r in column %r is not one of the questionnaire's labels" % (v, col))
    return out


def weights(rows, names, S):
    if S["C7_weights"] == "none":
        return [1.0] * len(rows)
    if S["C7_weights"] != "column":
        stop("C7_weights must be none or column")
    c = S["C7_weight_column"]
    if c not in names:
        stop("weight column %r missing" % c)
    w = []
    for r in rows:
        try:
            w.append(float(r[c]))
        except ValueError:
            stop("weight %r is not a number" % r[c])
    return w


def share(codes, w, S):
    """Share of codes in C4_top_codes over the base of C5 (pooled counts, C8)."""
    top = set(S["C4_top_codes"])
    if S["C5_base"] == "all_kept":
        base = sum(w)
    elif S["C5_base"] == "answered":
        base = sum(wi for c, wi in zip(codes, w) if c is not None)
    else:
        stop("C5_base must be all_kept or answered")
    hi = max(S["C4_top_codes"])
    lo = min(S["C4_top_codes"])
    num = sum(wi for c, wi in zip(codes, w) if c in top)
    res = {
        "base_weighted": base,
        "base_n": len(codes) if S["C5_base"] == "all_kept" else sum(1 for c in codes if c is not None),
        "n_top": sum(1 for c in codes if c in top),
        "n_first": sum(1 for c in codes if c == hi),
        "n_second": sum(1 for c in codes if c == lo),
        "pct_top": 100.0 * num / base if base else float("nan"),
        "pct_first": 100.0 * sum(wi for c, wi in zip(codes, w) if c == hi) / base if base else float("nan"),
        "pct_second": 100.0 * sum(wi for c, wi in zip(codes, w) if c == lo) / base if base else float("nan"),
    }
    return res


def welch(a, b, how_d):
    n1, n2 = len(a), len(b)
    if n1 < 2 or n2 < 2:
        return None
    m1, m2 = sum(a) / n1, sum(b) / n2
    v1 = sum((x - m1) ** 2 for x in a) / (n1 - 1)
    v2 = sum((x - m2) ** 2 for x in b) / (n2 - 1)
    se2 = v1 / n1 + v2 / n2
    t = (m1 - m2) / math.sqrt(se2)
    df = se2 ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1))
    if how_d == "pooled_sd":
        sd = math.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
    elif how_d == "average_sd":
        sd = math.sqrt((v1 + v2) / 2)
    else:
        stop("C9_d must be pooled_sd or average_sd")
    return {"n_users": n1, "n_never": n2, "mdiff": m1 - m2, "t": t, "df": df, "d": (m1 - m2) / sd}


def main():
    args = sys.argv[1:]
    sfile = os.path.join(HERE, "settings.json")
    if "--settings" in args:
        i = args.index("--settings")
        sfile = args[i + 1]
        args = args[:i] + args[i + 2:]
    if not args:
        stop(__doc__)
    inp = args[0]
    out = args[1] if len(args) > 1 else os.path.join(HERE, "..", "out")
    S = json.load(open(sfile))
    qfile = os.path.join(inp, S["questionnaire_file"])
    if not os.path.exists(qfile):
        stop("questionnaire not found: " + qfile)
    Q = read_questionnaire(qfile)
    names, rows = read_export(os.path.join(inp, S["export_file"]))
    kept, flow = select_students(rows, names, Q, S)
    if S.get("C6_universities") != "pooled":
        stop("C6_universities must be pooled")
    w = weights(kept, names, S)

    results = {}
    codes_by_item = {}
    for tag, (qn, it) in (("career", S["main_item"]), ("degree", S["side_item"])):
        col = find_column(names, Q, S, qn, it)
        codes = code_item(kept, col, Q[qn]["labels"])
        codes_by_item[tag] = codes
        results[tag] = share(codes, w, S)

    use_col = find_column(names, Q, S, S["C9_use_question"])
    ul = Q[S["C9_use_question"]]["labels"]
    users_label, never_label = ul[S["C9_users_label_index"]], ul[S["C9_never_label_index"]]
    tests = {}
    for tag in ("career", "degree"):
        a = [c for r, c in zip(kept, codes_by_item[tag]) if c is not None and r[use_col].strip() == users_label]
        b = [c for r, c in zip(kept, codes_by_item[tag]) if c is not None and r[use_col].strip() == never_label]
        tests[tag] = welch(a, b, S["C9_d"])

    os.makedirs(out, exist_ok=True)
    nd = S["C10_decimals"]
    with open(os.path.join(out, "summary.txt"), "w") as f:
        for k, v in flow.items():
            f.write("%s: %d\n" % (k, v))
        for tag in ("career", "degree"):
            r = results[tag]
            f.write("%s_base_n: %d\n" % (tag, r["base_n"]))
            f.write("%s_base_weighted: %.6f\n" % (tag, r["base_weighted"]))
            f.write("%s_n_very: %d\n" % (tag, r["n_first"]))
            f.write("%s_n_quite: %d\n" % (tag, r["n_second"]))
            f.write("%s_pct_very: %.6f\n" % (tag, r["pct_first"]))
            f.write("%s_pct_quite: %.6f\n" % (tag, r["pct_second"]))
            f.write("%s_pct_very_or_quite: %.6f\n" % (tag, r["pct_top"]))
            f.write("%s_pct_very_or_quite_rounded: %.*f\n" % (tag, nd, round_half_up(r["pct_top"], nd)))
            t = tests[tag]
            if t:
                for k in ("n_users", "n_never", "mdiff", "t", "df", "d"):
                    f.write("%s_welch_%s: %.6f\n" % (tag, k, t[k]))
    with open(os.path.join(out, "choices.tsv"), "w") as f:
        f.write("switch\tvalue\tdefault meaning\tplace in the paper\n")
        for k, meaning, place in CHOICES:
            f.write("%s\t%s\t%s\t%s\n" % (k, json.dumps(S.get(k)), meaning, place))
    print("done: %d rows read, %d kept; outputs in %s" % (flow["rows_in_file"], flow["after_duplicates"], out))


if __name__ == "__main__":
    main()
