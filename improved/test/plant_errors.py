"""Plant one error at a time in a copy of code/ and check that test/test_all.py fails on each.

Usage: python3 test/plant_errors.py <questionnaire docx> [--write <file>]
Exit 1 if any planted error passes the tests.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "..", "code")

PLANTS = [
    ("P1 top two widened to the top three (neutral counted)",
     'top = set(S["C4_top_codes"])', 'top = set(S["C4_top_codes"]) | {3}'),
    ("P2 scale reversed",
     "codes = {lab: k - i for i, lab in enumerate(labels)}", "codes = {lab: i + 1 for i, lab in enumerate(labels)}"),
    ("P3 blanks left out of the base under the default",
     "        base = sum(w)\n", "        base = sum(wi for c, wi in zip(codes, w) if c is not None)\n"),
    ("P4 consent screening skipped",
     'consent = [r for r in rows if all(r[ccol[n]].strip() == yes[n] for n in S["C2_consent_questions"])]',
     "consent = list(rows)"),
    ("P5 deduplication skipped",
     "        if k and k in seen:\n", "        if False:\n"),
    ("P6 degree item read in place of the career item",
     'for tag, (qn, it) in (("career", S["main_item"]), ("degree", S["side_item"])):',
     'for tag, (qn, it) in (("career", S["side_item"]), ("degree", S["main_item"])):'),
    ("P7 one university only",
     "    w = weights(kept, names, S)\n",
     '    kept = [r for r in kept if "bangor" in r[find_column(names, Q, S, 8)].lower()]\n    w = weights(kept, names, S)\n'),
    ("P8 overall share as the mean of the university shares",
     '    use_col = find_column(names, Q, S, S["C9_use_question"])\n',
     '    ucol = find_column(names, Q, S, 8)\n'
     '    for tag in ("career", "degree"):\n'
     '        parts = []\n'
     '        for u in ("bangor", "brunel"):\n'
     '            idx = [i for i, r in enumerate(kept) if u in r[ucol].lower()]\n'
     '            parts.append(share([codes_by_item[tag][i] for i in idx], [w[i] for i in idx], S)["pct_top"])\n'
     '        results[tag]["pct_top"] = sum(parts) / len(parts)\n'
     '    use_col = find_column(names, Q, S, S["C9_use_question"])\n'),
    ("P9 'Not sure' users put in the never-used group",
     "r[use_col].strip() == never_label]", "r[use_col].strip() != users_label]"),
    ("P10 pooled-variance df in place of the Welch df",
     "    df = se2 ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1))\n", "    df = n1 + n2 - 2.0\n"),
    ("P11 last submission kept in place of the first",
     'if S["C3_keep"] == "last":', 'if S["C3_keep"] == "first":'),
]


def main():
    docx = os.path.abspath(sys.argv[1])
    write = sys.argv[sys.argv.index("--write") + 1] if "--write" in sys.argv else None
    lines = []
    bad = 0
    for name, old, new in PLANTS:
        tmp = tempfile.mkdtemp(prefix="p3533-")
        cdir = os.path.join(tmp, "code")
        shutil.copytree(CODE, cdir, ignore=shutil.ignore_patterns("__pycache__"))
        f = os.path.join(cdir, "run_all.py")
        src = open(f).read()
        n = src.count(old)
        if n != 1:
            lines.append("NOT PLANTED (%d matches)\t%s" % (n, name))
            bad += 1
            shutil.rmtree(tmp)
            continue
        open(f, "w").write(src.replace(old, new))
        p = subprocess.run([sys.executable, os.path.join(HERE, "test_all.py"), docx, cdir, "--quiet",
                            "--write", os.path.join(tmp, "c.txt")], capture_output=True, text=True)
        nfail = sum(1 for l in open(os.path.join(tmp, "c.txt")) if l.startswith("FAILED")) if os.path.exists(os.path.join(tmp, "c.txt")) else -1
        if p.returncode == 1:
            lines.append("caught (%d checks failed)\t%s" % (nfail, name))
        else:
            lines.append("NOT CAUGHT\t%s" % name)
            bad += 1
        shutil.rmtree(tmp)
    lines.append("%d planted, %d caught" % (len(PLANTS), len(PLANTS) - bad))
    print("\n".join(lines))
    if write:
        open(write, "w").write("Planted errors, each in a copy of code/run_all.py, run through test/test_all.py on made-up exports.\n"
                               + "\n".join(lines) + "\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
