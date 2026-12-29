"""Read the questionnaire (Appendix A of the supplement, Data_Sheet_1.docx) at run time.

No wording of the authors is typed in this code: question texts, statements and answer labels come from the file.
Returns {number: {"number", "type", "text", "labels", "statements"}}.
"""
import re
import zipfile


def _text(xml):
    return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", xml))


def _unescape(s):
    return (s.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
             .replace("&quot;", '"').replace("&apos;", "'").replace("\xa0", " ").strip())


def norm(s):
    """Normalised form used to find a column by its wording: lower case, one space, plain quotes."""
    s = _unescape(s).lower()
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s).strip()


def read_questionnaire(path):
    with zipfile.ZipFile(path) as z:
        x = z.read("word/document.xml").decode("utf-8")
    tables = re.findall(r"<w:tbl>.*?</w:tbl>", x, re.S)
    if not tables:
        raise ValueError("no table in the questionnaire file")
    out = {}
    for row in re.findall(r"<w:tr[ >].*?</w:tr>", tables[0], re.S):
        cells = re.findall(r"<w:tc>.*?</w:tc>", row, re.S)
        if len(cells) != 4:
            continue
        paras = [[_unescape(_text(p)) for p in re.findall(r"<w:p[ >].*?</w:p>", c, re.S)] for c in cells]
        num = paras[0][0] if paras[0] else ""
        if not num.isdigit():
            continue  # header row
        fmt = [p for p in paras[3] if p]
        first = fmt[0] if fmt else ""
        labels = []
        statements = []
        if ":" in first:
            kind, rest = first.split(":", 1)
            parts = re.split(r",?\s*for each of the following:?", rest, maxsplit=1)
            labels = [a.strip() for a in parts[0].split(";") if a.strip()]
            if len(parts) > 1:
                statements += [a.strip() for a in parts[1].split(";") if a.strip()]
        elif "/" in first:
            labels = [a.strip() for a in first.split("/") if a.strip()]
        for p in fmt[1:]:
            statements += [a.strip() for a in p.split(";") if a.strip()]
        out[int(num)] = {"number": int(num), "type": paras[1][0] if paras[1] else "",
                         "text": " ".join(p for p in paras[2] if p), "labels": labels, "statements": statements}
    if not out:
        raise ValueError("no question rows read from the questionnaire file")
    return out


def item_text(Q, number, item):
    """Wording of question <number>, or of its statement <item> (1-based) when item is not None."""
    q = Q[number]
    if item is None:
        return q["text"]
    return q["statements"][item - 1]
