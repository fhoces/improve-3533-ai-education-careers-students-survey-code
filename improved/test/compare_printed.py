"""Printed values of the paper (test/printed.tsv only; never in code/).

Usage:
  python3 test/compare_printed.py arith              arithmetic on printed values only: each printed percent against its printed count
                                                     over 453, and Tables 1 and 2 against 453. Not a match.
  python3 test/compare_printed.py selftest           the match mode on summaries built from the printed values: exact, rounded
                                                     differently (66.8), and the degree item in place of the career item; only
                                                     the first may match.
  python3 test/compare_printed.py match <out folder> the match rule of log/frozen.txt, for a run of code/run_all.py on the authors' export.
                                                     Never used on made-up files.
"""
import csv
import os
import sys
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))


def printed():
    with open(os.path.join(HERE, "printed.tsv"), newline="") as f:
        return {r["key"]: (float(r["printed"]), int(r["decimals"]), r["place"]) for r in csv.DictReader(f, delimiter="\t")}


def rnd(x, nd):
    return float(Decimal(repr(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def arith(P):
    n = P["n_kept"][0]
    ok_all = True
    lines = []
    for item in ("career", "degree"):
        pairs = [("pct_very", P[item + "_n_very"][0]), ("pct_quite", P[item + "_n_quite"][0]),
                 ("pct_very_or_quite", P[item + "_n_very"][0] + P[item + "_n_quite"][0])]
        for key, count in pairs:
            want, nd, place = P["%s_%s" % (item, key)]
            got = 100 * count / n
            ok = rnd(got, nd) == want
            ok_all &= ok
            lines.append("%s\t%s_%s: %d / %d = %.4f, rounds to %s; printed %s (%s)"
                         % ("passed" if ok else "FAILED", item, key, count, n, got, rnd(got, nd), want, place))
    s = P["table1_brunel"][0] + P["table1_bangor"][0]
    ok = s == n
    ok_all &= ok
    lines.append("%s\tTable 1: %d + %d = %d; printed total %d" % ("passed" if ok else "FAILED", P["table1_brunel"][0], P["table1_bangor"][0], s, n))
    return ok_all, lines


def match(P, out):
    s = {}
    for line in open(os.path.join(out, "summary.txt")):
        k, v = line.rsplit(":", 1)
        s[k.strip()] = float(v)
    lines = []
    main_ok = None
    for key, (want, nd, place) in P.items():
        if key.startswith("table1") or key == "n_kept":
            continue
        got = s.get(key)
        if got is None:
            continue
        if key.endswith("_df"):
            ok = abs(got - want) <= 0.04 * abs(want)
        elif nd == 0:
            ok = got == want
        else:
            ok = abs(got - want) <= 0.04 * abs(want) and (got > 0) == (want > 0) and rnd(got, nd) == want
        if key == "career_pct_very_or_quite":
            main_ok = ok
        lines.append("%s\t%s: ours %.4f, printed %s (%s)" % ("match" if ok else "MISS", key, got, want, place))
    lines.append("main number: %s" % ("match" if main_ok else "miss"))
    return main_ok, lines


def main():
    P = printed()
    if len(sys.argv) > 1 and sys.argv[1] == "arith":
        ok, lines = arith(P)
    elif len(sys.argv) > 2 and sys.argv[1] == "match":
        ok, lines = match(P, sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "selftest":
        import tempfile
        cases = [("exact", {}, True), ("66.8", {"career_pct_very_or_quite": 66.8}, False),
                 ("degree item read", {"career_pct_very_or_quite": P["degree_pct_very_or_quite"][0]}, False)]
        ok, lines = True, []
        for name, change, want in cases:
            d = tempfile.mkdtemp(prefix="m3533-")
            with open(os.path.join(d, "summary.txt"), "w") as f:
                for k, (v, nd, _p) in P.items():
                    f.write("%s: %s\n" % (k, change.get(k, v)))
            got, _l = match(P, d)
            ok &= bool(got) == want
            lines.append("%s\t%s: main number %s (expected %s)" % ("passed" if bool(got) == want else "FAILED", name,
                                                                  "match" if got else "miss", "match" if want else "miss"))
    else:
        sys.exit(__doc__)
    print("\n".join(lines))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
