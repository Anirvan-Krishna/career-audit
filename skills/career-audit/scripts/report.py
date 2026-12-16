"""Build report.html and one Markdown file per section. Usage: report.py --run RUN_DIR

Refuses to build if any stage fails validation.
"""
import argparse
import sys
from datetime import date
from html import escape
from pathlib import Path
from string import Template

from control import guard
from postings import age_days, load_ledger
from validate import STAGES, load, run_stage

SKILL = Path(__file__).resolve().parent.parent
VERDICTS = {"strong": "Strong", "competitive": "Competitive", "needs-work": "Needs work", "trash": "Trash"}
ADVICE = {"apply": "Apply", "apply-with-referral": "Apply with a referral", "fix-first": "Fix the resume first", "skip": "Skip"}
GROUPS = {"startup": "Startup", "mnc": "MNC", "established": "Other established employer"}
ORDER = {"High": 0, "Mid": 1, "Low": 2}
ISOLATION = {"subagent": "a separate agent", "new-session": "a new session",
             "same-session": "the same session, so it is less independent"}


# ---------- formatting. All content is untrusted, so everything goes through h() or md(). ----------

def h(x):
    return escape(str(x if x is not None else ""), quote=True)


def link(url, text):
    url = str(url or "")
    if not url.startswith(("https://", "http://")):
        return h(text)
    return f'<a href="{h(url)}" rel="noreferrer noopener" target="_blank">{h(text)}</a>'


def ul(rows, empty=""):
    rows = list(rows)
    return "<ul>" + "".join(f"<li>{x}</li>" for x in rows) + "</ul>" if rows else (f"<p>{empty}</p>" if empty else "")


def rate(x):
    return f'<span class="rate {h(x)}">{h(x)}</span>'


def effort(x):
    return f"{x['effort'].capitalize()} effort"


def md(x):
    s = " ".join(str(x if x is not None else "").split())
    for ch in "\\`*_[]<>|":
        s = s.replace(ch, "\\" + ch)
    return s


def bullets(rows, empty=""):
    return [f"- {x}" for x in rows] or ([empty] if empty else [])


class Context:
    def __init__(self, run):
        self.d = {s: load(run, s) for s in STAGES}
        self.ledger = load_ledger(run)
        prof, ver = self.d["profile"], self.d["verdict"]
        self.role = {x["id"]: x for x in self.d["roles"]["roles"]}
        self.claims = {c["id"]: c["text"] for c in prof["claims"]}
        self.claims |= {u["id"]: "You told us: " + u["text"] for u in prof["user_facts"]}
        self.problems = {b["id"]: b["text"] for b in ver["bins"]} | {i["id"]: i["text"] for i in prof["issues"]}
        self.problems |= {q["id"]: f"{x['title']}: {q['text']}" for x in self.role.values() for q in x["requirements"]}
        self.edits = {e["id"]: e for e in self.d["edits"]["edits"]}

    def ev(self, refs):
        return f'<br><small>Evidence: {h("; ".join(self.claims[c] for c in refs))}</small>' if refs else ""

    def ev_md(self, refs):
        return f" (evidence: {md('; '.join(self.claims[c] for c in refs))})" if refs else ""

    def edit_name(self, eid):
        e = self.edits[eid]
        target = self.claims.get(e["target"], e["target"])
        return f"{eid}. {e['action'].capitalize()}: {target if len(target) < 90 else target[:87].rstrip() + '...'}"


# ---------- sections: each returns (html, markdown lines) ----------

def roles_section(c):
    screens = sorted(c.d["screening"]["screens"], key=lambda s: ORDER[s["rating"]])
    o = ["<h2 id=roles>Which roles fit</h2><div class=scroll><table><tr><th>Role<th>Level<th>Rating<th>Why</tr>"]
    for s in screens:
        x = c.role[s["role_id"]]
        o.append(f"<tr><td>{h(x['title'])}<td>{h(x['seniority'])}<td>{rate(s['rating'])}<td>{h(s['summary'])}</tr>")
    o.append("</table></div>")
    t = ["# Roles", ""]
    for s in screens:
        x = c.role[s["role_id"]]
        reqs = {q["id"]: q for q in x["requirements"]}
        n = len(set(x["benchmark_postings"]))
        o.append(f"<details><summary><strong>{h(x['title'])}</strong> {rate(s['rating'])}</summary><p>{h(s['first_impression'])}</p>")
        o.append("<h4>What works</h4>" + ul((h(g["text"]) + c.ev(g["claims"]) for g in s["strengths"]), "Nothing that would move a recruiter."))
        o.append("<h4>What doesn't</h4>" + ul((f"{h(g['text'])}<br><small>{effort(g)}: {h(g['fix'])}</small>" for g in s["gaps"]),
                                             "No significant gaps found."))
        o.append(f"<h4>Compared with {n} live posting{'s' if n != 1 else ''}</h4><div class=scroll><table>"
                 "<tr><th>Requirement<th>Type<th>Seen in<th>Met</tr>")
        for k in s["requirements"]:
            q = reqs[k["req_id"]]
            note = f"<br><small>{h(k['note'])}</small>" if k.get("note") else ""
            o.append(f"<tr><td>{h(q['text'])}{note}<td>{h(q['kind'])}<td>{q['seen_in']} of {n}<td>{h(k['met'])}</tr>")
        o.append("</table></div>" + (f"<p>{h(x['thin_market_note'])}</p>" if x.get("thin_market_note") else ""))
        o.append("<h4>Postings used</h4>" + ul(link(c.ledger[u]["url"], f"{c.ledger[u]['title']}, {c.ledger[u]['company']}")
                                               for u in x["benchmark_postings"]) + "</details>")
        t += [f"## {md(x['title'])} ({md(x['seniority'])}): {s['rating']}", "", md(s["summary"]), "", "**What works**", ""]
        t += bullets((md(g["text"]) + c.ev_md(g["claims"]) for g in s["strengths"]), "Nothing that would move a recruiter.")
        t += ["", "**What doesn't**", ""]
        t += bullets((f"{md(g['text'])} {effort(g)}: {md(g['fix'])}" for g in s["gaps"]), "No significant gaps found.")
        t += ["", "**Requirements**", ""]
        t += bullets(f"{md(reqs[k['req_id']]['text'])} ({reqs[k['req_id']]['kind']}): {k['met']}" for k in s["requirements"]) + [""]
    out = c.d["roles"]["ruled_out"]
    if out:
        o.append("<h3>Ruled out</h3>" + ul(f"<strong>{h(x['title'])}:</strong> {h(x['reason'])}" for x in out))
        t += ["## Ruled out", ""] + bullets(f"**{md(x['title'])}:** {md(x['reason'])}" for x in out)
    return o, t


def verdict_section(c):
    v, issues = c.d["verdict"], c.d["profile"]["issues"]
    o = ["<h2 id=resume>Your resume as it stands</h2><h3>What can get it selected</h3>",
         ul((h(s["text"]) + c.ev(s["claims"]) for s in v["selects"]), "Nothing."),
         "<h3>What can get it binned</h3>",
         ul((f"<strong>{h(b['severity'].capitalize())}:</strong> {h(b['text'])}{c.ev(b.get('claims'))}" for b in v["bins"]),
            "Nothing significant.")]
    t = ["# Resume verdict", "", f"**{VERDICTS[v['verdict']]}.** {md(v['one_line'])}", "", "## What can get it selected", ""]
    t += bullets((md(s["text"]) + c.ev_md(s["claims"]) for s in v["selects"]), "Nothing.")
    t += ["", "## What can get it binned", ""]
    t += bullets((f"**{b['severity'].capitalize()}:** {md(b['text'])}{c.ev_md(b.get('claims'))}" for b in v["bins"]), "Nothing significant.")
    if issues:
        o.append("<h3>Errors and inconsistencies</h3>" + ul(h(i["text"]) for i in issues))
        t += ["", "## Errors and inconsistencies", ""] + bullets(md(i["text"]) for i in issues)
    return o, t


def edits_section(c):
    d = c.d["edits"]
    o, t = ["<h2 id=edits>Resume edits</h2>"], ["# Resume edits", ""]
    if not d["edits"]:
        o.append("<p>No edits are worth making.</p>")
        t += ["No edits are worth making.", ""]
    for e in d["edits"]:
        name, fixes = c.edit_name(e["id"]), "; ".join(c.problems[a] for a in e["addresses"])
        o.append(f'<div class=card id="{h(e["id"])}"><h3>{h(name)}</h3><p>{h(e["why"])}</p>')
        t += [f"## {md(name)}", "", md(e["why"]), ""]
        for k in ("before", "after"):
            if e.get(k):
                o.append(f"<small>{k.capitalize()}</small><div class=quote>{h(e[k])}</div>")
                t.append(f"- **{k.capitalize()}:** {md(e[k])}")
        o.append(f"<small>Solves: {h(fixes)}</small></div>")
        t += [f"- **Solves:** {md(fixes)}", ""]
    if d["real_gaps"]:
        o.append("<h3>Gaps that wording can't fix</h3>"
                 + ul(f"{h(g['text'])}<br><small>{effort(g)}: {h(g['work'])}</small>" for g in d["real_gaps"]))
        t += ["## Gaps that wording can't fix", ""] + bullets(f"{md(g['text'])} {effort(g)}: {md(g['work'])}" for g in d["real_gaps"]) + [""]
    still_open = [q for q in d["questions"] if not q.get("answer")]
    if still_open:
        o.append("<h3>Questions still open</h3>" + ul(h(q["text"]) for q in still_open))
        t += ["## Questions still open", ""] + bullets(md(q["text"]) for q in still_open)
    return o, t


def companies_section(c):
    d, counts = c.d["companies"], c.d["intake"]["counts"]
    fits = {f["company_id"]: f for f in c.d["fit"]["fits"]}
    comps = sorted(d["companies"], key=lambda x: ORDER[fits[x["id"]]["rating"]])
    o, t = ["<h2 id=companies>Companies with a live posting</h2>"], ["# Companies", ""]
    for g, n in counts.items():
        have = sum(x["group"] == g for x in comps)
        if n:
            why = (d.get("shortfall") or {}).get(g, "") if have < n else ""
            o.append(f"<p>{h(GROUPS.get(g, g))}: {have} of {n} requested. {h(why)}</p>")
            t += [f"{GROUPS.get(g, g)}: {have} of {n} requested. {md(why)}".strip(), ""]
    if comps:
        menus = [("Type", "group", [(g, GROUPS.get(g, g)) for g, n in counts.items() if n]), ("Fit", "rating", [(x, x) for x in ORDER]),
                 ("Role", "role", sorted({(x["role_id"], c.role[x["role_id"]]["title"]) for x in comps}))]
        o.append("<div class=filters>" + "".join(
            f'<label>{label} <select name={name}><option value="">All</option>'
            + "".join(f'<option value="{h(k)}">{h(v)}</option>' for k, v in opts) + "</select></label>"
            for label, name, opts in menus) + "</div><p class=dim id=shown role=status></p>")
    for x in comps:
        f, p, rec = fits[x["id"]], c.ledger[x["posting_url"]], x.get("recruiter")
        group = GROUPS.get(x["group"], x["group"])
        risks = {k["id"]: k["text"] for k in f["rejection_risks"]}
        when = f"Published {p['first_published']} ({age_days(p['first_published'])} days ago)"
        o.append(f'<article class=card data-group="{h(x["group"])}" data-rating="{h(f["rating"])}" data-role="{h(x["role_id"])}">'
                 f"<div class=head><h3>{h(x['name'])}</h3><span>{h(group)}, fit {rate(f['rating'])}</span></div>"
                 f"<p>{link(p['url'], p['title'])}<br><small>{h(p['location'] or 'Location: see posting')}. {when}.</small><br>{link(x['careers_url'], 'Careers page')}</p>"
                 f"<p><strong>{ADVICE[f['advice']]}.</strong> {h(f['advice_reason'])}</p>")
        o.append("<h4>Why you're a good candidate</h4>" + ul((h(g["text"]) + c.ev(g["claims"]) for g in f["why_good"]), "No strong reason found."))
        o.append("<h4>What can get you rejected</h4>" + ul(
            f"<strong>{h(k['severity'].capitalize())}:</strong> {h(k['text'])}"
            + (f"<br><small>Posting says: “{h(k['jd_quote'])}”</small>" if k.get("jd_quote") else "") for k in f["rejection_risks"]))
        o.append("<h4>Which resume edits help here</h4>" + ul(
            (f'<a href="#{h(e["edit_id"])}">{h(c.edit_name(e["edit_id"]))}</a><br>{h(e["how"])}'
             f'<br><small>Reduces this risk: {h(risks[e["risk_id"]])}</small>' for e in f["edits_that_help"]),
            f"None. {h(f.get('no_edit_helps_reason'))}"))
        who = f"{link(rec['source_url'], rec['name'])}, {h(rec.get('title') or 'title not listed')}." if rec else "Not found."
        o.append(f"<h4>Recruiter</h4><p>{who} {h(x['recruiter_note'])}</p><small>Eligibility: {h(x['eligibility'])}<br>"
                 f"Why it counts as {h(group)}: {link(x['group_evidence']['url'], x['group_evidence']['text'])}</small></article>")
        who = f"{md(rec['name'])}, {md(rec.get('title') or 'title not listed')} <{rec['source_url']}>." if rec else "Not found."
        t += [f"## {md(x['name'])} ({group}): {f['rating']}", "",
              f"- **Posting:** {md(p['title'])}, {md(p['location'] or 'Location: see posting')}. {when}. <{p['url']}>",
              f"- **Careers page:** <{x['careers_url']}>", f"- **Advice:** {ADVICE[f['advice']]}. {md(f['advice_reason'])}",
              f"- **Eligibility:** {md(x['eligibility'])}", f"- **Recruiter:** {who} {md(x['recruiter_note'])}",
              "", "**Why you're a good candidate**", ""]
        t += bullets((md(g["text"]) + c.ev_md(g["claims"]) for g in f["why_good"]), "No strong reason found.")
        t += ["", "**What can get you rejected**", ""]
        t += bullets(f"{k['severity'].capitalize()}: {md(k['text'])}" for k in f["rejection_risks"])
        t += ["", "**Which resume edits help here**", ""]
        t += bullets((f"{md(c.edit_name(e['edit_id']))} {md(e['how'])}" for e in f["edits_that_help"]),
                     f"None. {md(f.get('no_edit_helps_reason'))}") + [""]
    if d["near_misses"]:
        o.append("<details><summary>Relevant companies that didn't qualify</summary>"
                 + ul(f"<strong>{link(x.get('url'), x['name'])}:</strong> {h(x['reason'])}" for x in d["near_misses"]) + "</details>")
        t += ["## Relevant companies that didn't qualify", ""] + bullets(f"**{md(x['name'])}:** {md(x['reason'])}" for x in d["near_misses"])
    return o, t


def build(run):
    c = Context(run)
    prof, ver = c.d["profile"], c.d["verdict"]
    body = [f"<h1>Career audit: {h(prof['name'])}</h1><p class=dim>{date.today():%d %B %Y}</p>"
            f"<p class=verdict><strong>{VERDICTS[ver['verdict']]}.</strong> {h(ver['one_line'])}</p>"
            '<nav><a href="#roles">Roles</a><a href="#resume">Resume verdict</a><a href="#edits">Resume edits</a>'
            '<a href="#companies">Companies</a><a href="#method">How this was checked</a></nav>']
    files = {}
    for name, section in (("roles.md", roles_section), ("resume-verdict.md", verdict_section),
                          ("resume-edits.md", edits_section), ("companies.md", companies_section)):
        o, t = section(c)
        body += o
        files[name] = "\n".join(t).rstrip() + "\n"
    notes = [f for f in c.d["audit"]["findings"] if f["severity"] == "note"]
    body.append("<h2 id=method>How this was checked</h2>" + ul([
        "Ratings are a model's judgement against live postings. They are not odds of being shortlisted.",
        f"Screening was done in {ISOLATION[c.d['screening']['method']]}. The final audit was done in {ISOLATION[c.d['audit']['method']]}.",
        "Posting dates and descriptions came from job boards or company pages. Postings can close at any time."])
        + ("<h3>Audit notes</h3>" + ul(f"{h(f['where'])}: {h(f['text'])}" for f in notes) if notes else ""))
    page = Template((SKILL / "assets" / "report.html").read_text(encoding="utf-8")).substitute(
        title=h(f"Career audit: {prof['name']}"), body="\n".join(body))
    return page, files


def main(argv):
    guard()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", required=True)
    run = Path(ap.parse_args(argv).run)
    for s in STAGES:
        errors = run_stage(s, run).errors
        if errors:
            print(f"Not building: {s} fails validation.\n" + "\n".join(f"ERROR: {e}" for e in errors))
            return 1
    page, files = build(run)
    (run / "report.html").write_text(page, encoding="utf-8")
    for name, text in files.items():
        (run / name).write_text(text, encoding="utf-8")
    print(f"Built {(run / 'report.html').resolve()}\nAlso: {', '.join(files)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
