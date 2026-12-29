"""Checks of code/run_all.py on made-up exports (test/make_fake.py), against values computed here from the generator's own record of each
made-up student (numpy and scipy, a path that does not read the export).

Usage: python3 test/test_all.py <questionnaire docx> [<code folder>] [--quiet] [--write <checks file>]
Exit 1 if any check fails. Made-up files go in a fresh temporary folder. The numbers are from made-up files and mean nothing about the
students surveyed.
"""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_fake import make  # noqa: E402

TOL = 1e-5
results = []


def check(name, got, want, tol=TOL):
    if isinstance(want, str) or isinstance(got, str):
        ok = got == want
    else:
        ok = got is not None and want is not None and abs(got - want) <= tol
    results.append((ok, name, got, want))


def run(code_dir, inputs, out, settings=None):
    cmd = [sys.executable, os.path.join(code_dir, "run_all.py"), inputs, out]
    if settings:
        cmd += ["--settings", settings]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def summary(out):
    d = {}
    for line in open(os.path.join(out, "summary.txt")):
        k, v = line.rsplit(":", 1)
        d[k.strip()] = float(v)
    return d


def settings_with(code_dir, tmp, name, **kw):
    S = json.load(open(os.path.join(code_dir, "settings.json")))
    S.update(kw)
    p = os.path.join(tmp, name + ".json")
    json.dump(S, open(p, "w"))
    return p


def expect(R, use_labels, base="all_kept", weighted=False, how_d="pooled_sd"):
    """True values from the generator's records R (one per kept student)."""
    E = {}
    for tag in ("career", "degree"):
        c = [r[tag] for r in R]
        w = np.array([r["w"] if weighted else 1.0 for r in R])
        ans = np.array([x is not None for x in c])
        top = np.array([x in (4, 5) for x in c])
        b = w.sum() if base == "all_kept" else w[ans].sum()
        E[tag + "_pct_very_or_quite"] = 100 * w[top].sum() / b
        E[tag + "_pct_very"] = 100 * w[np.array([x == 5 for x in c])].sum() / b
        E[tag + "_n_very"] = sum(1 for x in c if x == 5)
        E[tag + "_n_quite"] = sum(1 for x in c if x == 4)
        E[tag + "_base_n"] = len(c) if base == "all_kept" else int(ans.sum())
        E[tag + "_pct_rounded"] = float(Decimal(repr(float(E[tag + "_pct_very_or_quite"]))).quantize(Decimal("0.1"), ROUND_HALF_UP))
        a = np.array([r[tag] for r in R if r[tag] is not None and r["use"] == use_labels[0]], float)
        n = np.array([r[tag] for r in R if r[tag] is not None and r["use"] == use_labels[1]], float)
        tt = stats.ttest_ind(a, n, equal_var=False)
        E[tag + "_welch_t"] = float(tt.statistic)
        E[tag + "_welch_df"] = float(tt.df)
        E[tag + "_welch_mdiff"] = a.mean() - n.mean()
        E[tag + "_welch_n_users"] = len(a)
        E[tag + "_welch_n_never"] = len(n)
        if how_d == "pooled_sd":
            sd = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(n) - 1) * n.var(ddof=1)) / (len(a) + len(n) - 2))
        else:
            sd = np.sqrt((a.var(ddof=1) + n.var(ddof=1)) / 2)
        E[tag + "_welch_d"] = (a.mean() - n.mean()) / sd
    return E


def compare(label, out, E, flows):
    s = summary(out)
    for k, v in flows.items():
        check("%s %s" % (label, k), s.get(k), v, 0)
    for tag in ("career", "degree"):
        for k in ("pct_very_or_quite", "pct_very", "n_very", "n_quite", "base_n", "welch_t", "welch_df", "welch_mdiff",
                  "welch_n_users", "welch_n_never", "welch_d"):
            check("%s %s_%s" % (label, tag, k), s.get("%s_%s" % (tag, k)), float(E["%s_%s" % (tag, k)]))
        check("%s %s_rounded" % (label, tag), s.get(tag + "_pct_very_or_quite_rounded"), E[tag + "_pct_rounded"])


def main():
    args = sys.argv[1:]
    quiet = "--quiet" in args
    args = [a for a in args if a != "--quiet"]
    write = None
    if "--write" in args:
        i = args.index("--write")
        write = args[i + 1]
        args = args[:i] + args[i + 2:]
    docx = os.path.abspath(args[0])
    code_dir = os.path.abspath(args[1]) if len(args) > 1 else os.path.join(HERE, "..", "code")
    tmp = tempfile.mkdtemp(prefix="t3533-")

    def flows(T, q5=False):
        return {"rows_in_file": T["rows_in_file"],
                "after_consent": T["after_consent_q5_only" if q5 else "after_consent"],
                "after_duplicates": T["after_duplicates_q5_only" if q5 else "after_duplicates"]}

    # 1. Defaults, three made-up exports
    for seed in (1, 2, 3):
        d = os.path.join(tmp, "f%d" % seed)
        T = make(docx, d, seed)
        rc, msg = run(code_dir, d, d + "/out")
        check("default seed %d runs" % seed, rc, 0, 0)
        if rc == 0:
            compare("default seed %d" % seed, d + "/out", expect(T["keep_first"], T["use_labels"]), flows(T))
    # 2. Base: those who answered
    d = os.path.join(tmp, "base")
    T = make(docx, d, 4)
    rc, _ = run(code_dir, d, d + "/out", settings_with(code_dir, tmp, "base", C5_base="answered"))
    check("answered base runs", rc, 0, 0)
    if rc == 0:
        compare("answered base", d + "/out", expect(T["keep_first"], T["use_labels"], base="answered"), flows(T))
    # 3. Keep the last of duplicate submissions (some students submit three times)
    d = os.path.join(tmp, "last")
    T = make(docx, d, 5, double_dups=True)
    rc, _ = run(code_dir, d, d + "/out", settings_with(code_dir, tmp, "last", C3_keep="last"))
    check("keep last runs", rc, 0, 0)
    if rc == 0:
        compare("keep last", d + "/out", expect(T["keep_last"], T["use_labels"]), flows(T))
    rc, _ = run(code_dir, d, d + "/out1")
    if rc == 0:
        compare("keep first, double duplicates", d + "/out1", expect(T["keep_first"], T["use_labels"]), flows(T))
    # 4. Consent read from question 5 only
    d = os.path.join(tmp, "q5")
    T = make(docx, d, 6)
    rc, _ = run(code_dir, d, d + "/out", settings_with(code_dir, tmp, "q5", C2_consent="q5_only"))
    check("q5_only runs", rc, 0, 0)
    if rc == 0:
        compare("q5_only", d + "/out", expect(T["q5_only"], T["use_labels"]), flows(T, q5=True))
    # 5. A weight column
    d = os.path.join(tmp, "w")
    T = make(docx, d, 7, weights=True)
    rc, _ = run(code_dir, d, d + "/out", settings_with(code_dir, tmp, "w", C7_weights="column", C7_weight_column="w"))
    check("weights run", rc, 0, 0)
    if rc == 0:
        s = summary(d + "/out")
        E = expect(T["keep_first"], T["use_labels"], weighted=True)
        for tag in ("career", "degree"):
            check("weights %s share" % tag, s.get(tag + "_pct_very_or_quite"), E[tag + "_pct_very_or_quite"])
            check("weights %s very" % tag, s.get(tag + "_pct_very"), E[tag + "_pct_very"])
    # 6. University text that cannot be read, and d with the average SD
    d = os.path.join(tmp, "unread")
    T = make(docx, d, 8, unread=True)
    rc, _ = run(code_dir, d, d + "/out", settings_with(code_dir, tmp, "avg", C9_d="average_sd"))
    check("unread university, average_sd runs", rc, 0, 0)
    if rc == 0:
        compare("unread university, average_sd", d + "/out", expect(T["keep_first"], T["use_labels"], how_d="average_sd"), flows(T))
    # 7. Column named in settings
    d = os.path.join(tmp, "named")
    T = make(docx, d, 9)
    p = os.path.join(d, "survey_export.csv")
    rows = list(csv.reader(open(p, newline="", encoding="utf-8")))
    sys.path.insert(0, os.path.join(code_dir))
    from questionnaire import read_questionnaire, item_text
    Q = read_questionnaire(docx)
    j = rows[0].index(item_text(Q, 30, 2))
    rows[0][j] = "career item (renamed)"
    csv.writer(open(p, "w", newline="", encoding="utf-8")).writerows(rows)
    rc, msg = run(code_dir, d, d + "/out0")
    check("renamed column without setting stops", int(rc != 0 and "STOP" in msg), 1, 0)
    rc, _ = run(code_dir, d, d + "/out", settings_with(code_dir, tmp, "named", C1_columns_by_name={"q30.2": "career item (renamed)"}))
    check("column named in settings runs", rc, 0, 0)
    if rc == 0:
        compare("column named in settings", d + "/out", expect(T["keep_first"], T["use_labels"]), flows(T))
    # 8. Stops
    d = os.path.join(tmp, "stops")
    T = make(docx, d, 10)
    e = os.path.join(tmp, "empty")
    os.makedirs(e)
    shutil.copy(docx, e)
    rc, msg = run(code_dir, e, e + "/out")
    check("missing export stops", int(rc != 0 and "STOP" in msg), 1, 0)
    e2 = os.path.join(tmp, "nodocx")
    os.makedirs(e2)
    shutil.copy(os.path.join(d, "survey_export.csv"), e2)
    rc, msg = run(code_dir, e2, e2 + "/out")
    check("missing questionnaire stops", int(rc != 0 and "STOP" in msg), 1, 0)
    p = os.path.join(d, "survey_export.csv")
    rows = list(csv.reader(open(p, newline="", encoding="utf-8")))
    j = rows[0].index(item_text(Q, 30, 2))
    bad = [r[:j] + r[j + 1:] for r in rows]
    csv.writer(open(p, "w", newline="", encoding="utf-8")).writerows(bad)
    rc, msg = run(code_dir, d, d + "/out")
    check("missing career column stops", int(rc != 0 and "STOP" in msg), 1, 0)
    for r in rows[1:]:
        if r[j]:
            r[j] = r[j] + " indeed"
            break
    csv.writer(open(p, "w", newline="", encoding="utf-8")).writerows(rows)
    rc, msg = run(code_dir, d, d + "/out")
    check("unknown label stops", int(rc != 0 and "STOP" in msg), 1, 0)

    shutil.rmtree(tmp)
    fails = [r for r in results if not r[0]]
    lines = ["Checks of code/run_all.py on made-up exports. Pairs are (ours, true value from the generator's records).",
             "Made-up data: these numbers say nothing about the students surveyed.", ""]
    for ok, name, got, want in results:
        lines.append("%s\t%s\t%s\t%s" % ("passed" if ok else "FAILED", name, got, want))
    lines.append("")
    lines.append("%d checks, %d passed, %d failed" % (len(results), len(results) - len(fails), len(fails)))
    if write:
        open(write, "w").write("\n".join(lines) + "\n")
    if not quiet:
        print("\n".join(lines[-1:] + [l for l in lines if l.startswith("FAILED")]))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
