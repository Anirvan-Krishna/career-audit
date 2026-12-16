"""Read profile sources. Prints text or JSON.

  profile_sources.py text FILE      PDF, DOCX, TXT, MD, TEX, HTML
  profile_sources.py github USER    public repositories
  profile_sources.py orcid ID       public works
  profile_sources.py doi DOI        publication record from Crossref
"""
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from control import guard
from web import get_json, strip_html

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_text(path):
    with zipfile.ZipFile(path) as z:
        info = z.getinfo("word/document.xml")
        if info.file_size > 20_000_000:
            raise ValueError("document is too large")
        data = z.read(info)
    if b"<!DOCTYPE" in data[:2000]:
        raise ValueError("unexpected DOCTYPE in document")
    out = []
    for p in ElementTree.fromstring(data).iter(W + "p"):
        line = "".join(t.text or "" if t.tag == W + "t" else "\t" if t.tag == W + "tab" else ""
                       for t in p.iter())
        out.append(line)
    return "\n".join(out)


def pdf_text(path):
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"], capture_output=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.decode("utf-8", "replace")
    try:
        from pypdf import PdfReader
    except ImportError:
        raise SystemExit("No PDF text extractor found. Read the PDF with your own file reader, "
                         "or `pip install pypdf`, or ask the user to paste the text.")
    return "\n".join(p.extract_text() or "" for p in PdfReader(str(path)).pages)


def file_text(path):
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        return pdf_text(path)
    if ext == ".docx":
        return docx_text(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    return strip_html(text) if ext in (".html", ".htm") else text


def extraction_notes(text):
    """What an automated resume parser would stumble on."""
    notes = []
    if len(text.strip()) < 300:
        notes.append("Almost no text came out. The file may be a scan or image, which parsers can't read.")
    odd = re.findall(r"[-�]|\(cid:\d+\)", text)
    if odd:
        notes.append(f"{len(odd)} unreadable symbols, probably icon fonts.")
    if not re.search(r"[\w.+-]+@[\w-]+\.\w+", text):
        notes.append("No email address found in the extracted text.")
    return notes


def github(user):
    user = urllib.parse.quote(user.strip().rstrip("/").split("/")[-1])
    repos = get_json(f"https://api.github.com/users/{user}/repos?per_page=100&sort=pushed")
    return [{"name": r["name"], "url": r["html_url"], "description": r["description"], "fork": r["fork"],
             "language": r["language"], "stars": r["stargazers_count"], "size_kb": r["size"],
             "created": r["created_at"][:10], "last_push": (r["pushed_at"] or "")[:10]} for r in repos]


def orcid(oid):
    m = re.search(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", oid)
    if not m:
        raise SystemExit("That is not an ORCID iD (0000-0000-0000-0000).")
    out = []
    for g in get_json(f"https://pub.orcid.org/v3.0/{m[0]}/works").get("group", []):
        w = g["work-summary"][0]
        ids = ((w.get("external-ids") or {}).get("external-id")) or []
        date = w.get("publication-date") or {}
        out.append({"title": w["title"]["title"]["value"], "type": w.get("type"),
                    "venue": (w.get("journal-title") or {}).get("value"),
                    "year": (date.get("year") or {}).get("value"),
                    "doi": next((i["external-id-value"] for i in ids if i["external-id-type"] == "doi"), None)})
    return out


def doi(d):
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d.strip())
    m = get_json("https://api.crossref.org/works/" + urllib.parse.quote(d, safe=""))["message"]
    return {"title": m.get("title"), "venue": m.get("container-title"), "type": m.get("type"),
            "published": m.get("published", {}).get("date-parts"),
            "authors": [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in m.get("author", [])]}


def main(argv):
    guard()
    if len(argv) != 2 or argv[0] not in ("text", "github", "orcid", "doi"):
        print(__doc__)
        return 2
    cmd, arg = argv
    if cmd == "text":
        text = file_text(arg)
        print(text)
        for n in extraction_notes(text):
            print(f"[extraction note] {n}")
    else:
        print(json.dumps({"github": github, "orcid": orcid, "doi": doi}[cmd](arg), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
