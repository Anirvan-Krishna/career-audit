"""Check a stage's output before moving on. Formats are in references/formats.md.

  validate.py STAGE --run RUN_DIR     STAGE: intake profile roles screening verdict edits companies fit audit
  validate.py status --run RUN_DIR    show finished stages and what comes next

Exit code 0 means pass. ERRORs must be fixed at the source, never by deleting inconvenient findings.
WARNINGs need a look.
"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from control import config, guard
from postings import age_days, load_ledger

STAGES = ["intake", "profile", "roles", "screening", "verdict", "edits", "companies", "fit", "audit"]
RATINGS = ("High", "Mid", "Low")
EFFORT = ("low", "mid", "high")
SEVERITY = ("fatal", "serious", "minor")
METHODS = ("subagent", "new-session", "same-session")
HYPE = re.compile(r"near[- ]certain|guaranteed? (interview|shortlist|offer|job)|perfect (fit|match|candidate)|\bno[- ]brainer|slam dunk|dream candidate"
                  r"|[⭐★🏆]|\d+\s*%\s*(chance|probab|likel|match|fit)|\b(chance|probability|likelihood) of \d+", re.I)


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def need(self, ok, msg):
        if not ok:
            self.errors.append(msg)
        return bool(ok)

    def warn(self, ok, msg):
        if not ok:
            self.warnings.append(msg)


# ---------- helpers ----------

def load(run, stage):
    f = Path(run) / f"{stage}.json"
    if not f.exists():
        raise SystemExit(f"ERROR: {f} does not exist. Finish the '{stage}' stage first.")
    try:
        return json.loads(f.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise SystemExit(f"ERROR: {f} is not valid JSON: {e}")


def items(r, d, key, where):
    v = d.get(key)
    if not r.need(isinstance(v, list), f"{where}: '{key}' must be a list"):
        return []
    good = [x for x in v if isinstance(x, dict)]
    r.need(len(good) == len(v), f"{where}: every entry in '{key}' must be an object")
    return good


def fields(r, x, names, where):
    for n in names:
        r.need(x.get(n) not in (None, "", []), f"{where}: missing '{n}'")


def ids(r, rows, where):
    seen = [x.get("id") for x in rows]
    r.need(all(seen) and len(set(seen)) == len(seen), f"{where}: every entry needs a unique id")
    return set(seen)


def cites(r, refs, known, where, required=True):
    refs = refs or []
    if required:
        r.need(refs, f"{where}: no evidence cited")
    for c in refs:
        r.need(c in known, f"{where}: cites {c}, which does not exist")


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


def no_hype(r, data, where):
    for s in strings(data):
        m = HYPE.search(s)
        r.need(not m, f"{where}: unsupported or inflated wording '{m and m[0]}'")


def squash(s):
    return re.sub(r"[\W_]+", " ", s or "").lower().strip()


def evidence_ids(profile):
    return {x.get("id") for k in ("claims", "user_facts") for x in profile.get(k, [])}


# ---------- stages ----------

def intake(r, d, run):
    fields(r, d, ["resume_path", "locations", "work_authorisation", "current_status", "counts"], "intake")
    counts = d.get("counts")
    if r.need(isinstance(counts, dict) and counts, "intake: counts must map each company group to a number"):
        for g, n in counts.items():
            r.need(g in config()["group_definitions"], f"intake: unknown company group '{g}'")
            r.need(type(n) is int and 0 <= n <= 50, f"intake: counts.{g} must be 0-50")


def profile(r, d, run):
    fields(r, d, ["name", "summary_facts"], "profile")
    claims = items(r, d, "claims", "profile")
    r.need(claims, "profile: no claims")
    known = ids(r, claims, "profile claims")
    for c in claims:
        w = f"claim {c.get('id')}"
        fields(r, c, ["section", "text", "source"], w)
        r.need(c.get("grade") in ("A", "B", "C", "D"), f"{w}: grade must be A, B, C or D")
        r.need(c.get("verified") in ("yes", "no", "contradicted", "unchecked"), f"{w}: bad 'verified' value")
    for i in items(r, d, "issues", "profile"):
        fields(r, i, ["id", "type", "text"], "profile issue")
        cites(r, i.get("claims"), known, f"issue {i.get('id')}", required=False)
    for u in items(r, d, "user_facts", "profile"):
        fields(r, u, ["id", "text"], "user fact")
        r.need(str(u.get("id", "")).startswith("U"), "user facts need ids like U1")


def roles(r, d, run):
    known, ledger = evidence_ids(load(run, "profile")), load_ledger(run)
    rows = items(r, d, "roles", "roles")
    r.need(rows, "roles: no roles")
    ids(r, rows, "roles")
    least = config()["min_benchmark_postings"]
    all_reqs = []
    for x in rows:
        w = f"role {x.get('id')}"
        fields(r, x, ["title", "seniority", "why_considered"], w)
        cites(r, x.get("claims"), known, w)
        urls = set(x.get("benchmark_postings") or [])
        for u in urls:
            r.need(u in ledger, f"{w}: benchmark posting was never fetched: {u}")
        if len(urls) < least:
            r.need(urls and x.get("thin_market_note"),
                   f"{w}: {len(urls)} benchmark postings. Needs {least}, or at least 1 plus a thin_market_note")
        reqs = items(r, x, "requirements", w)
        r.need(reqs, f"{w}: no requirements")
        all_reqs += reqs
        for q in reqs:
            fields(r, q, ["id", "text"], f"{w} requirement")
            r.need(q.get("kind") in ("hard", "core", "nice"), f"{w} {q.get('id')}: kind must be hard, core or nice")
            n = q.get("seen_in")
            r.need(type(n) is int and 1 <= n <= len(urls), f"{w} {q.get('id')}: seen_in must count benchmark postings")
    ids(r, all_reqs, "role requirements (unique across all roles)")
    for x in items(r, d, "ruled_out", "roles"):
        fields(r, x, ["title", "reason"], "ruled-out role")


def screening(r, d, run):
    known = evidence_ids(load(run, "profile"))
    by_id = {x["id"]: x for x in load(run, "roles")["roles"]}
    r.need(d.get("method") in METHODS, f"screening: method must be one of {METHODS}")
    rows = items(r, d, "screens", "screening")
    r.need(sorted(str(x.get("role_id")) for x in rows) == sorted(by_id), "screening: screen every role exactly once")
    for x in rows:
        role = by_id.get(x.get("role_id"))
        if not role:
            continue
        w = f"screen {x['role_id']}"
        fields(r, x, ["first_impression", "summary"], w)
        r.need(x.get("rating") in RATINGS, f"{w}: rating must be High, Mid or Low")
        kinds = {q["id"]: q["kind"] for q in role["requirements"]}
        checks = items(r, x, "requirements", w)
        r.need(sorted(str(c.get("req_id")) for c in checks) == sorted(kinds), f"{w}: assess every requirement exactly once")
        missed = {"hard": 0, "core": 0}
        for c in checks:
            r.need(c.get("met") in ("yes", "partial", "no"), f"{w} {c.get('req_id')}: met must be yes, partial or no")
            cites(r, c.get("claims"), known, f"{w} {c.get('req_id')}", required=c.get("met") != "no")
            k = kinds.get(c.get("req_id"))
            if c.get("met") == "no" and k in missed:
                missed[k] += 1
        if missed["hard"]:
            r.need(x.get("rating") == "Low", f"{w}: misses a hard requirement, so the rating must be Low")
        core = sum(k == "core" for k in kinds.values())
        if x.get("rating") == "High" and core:
            r.need(missed["core"] * 3 <= core, f"{w}: High, but more than a third of core requirements are unmet")
        for s in items(r, x, "strengths", w):
            fields(r, s, ["text"], w)
            cites(r, s.get("claims"), known, f"{w} strength")
        for g in items(r, x, "gaps", w):
            fields(r, g, ["text", "fix"], f"{w} gap")
            r.need(g.get("effort") in EFFORT, f"{w} gap: effort must be low, mid or high")
            r.need(g.get("fix_type") in ("wording", "evidence", "skill", "time", "unfixable"), f"{w} gap: bad fix_type")
    r.warn(len(rows) < 4 or any(x.get("rating") != "High" for x in rows),
           "screening: every role is High. Check that against the rubric.")
    no_hype(r, d, "screening")


def verdict(r, d, run):
    known = evidence_ids(load(run, "profile"))
    r.need(d.get("method") in METHODS, f"verdict: method must be one of {METHODS}")
    r.need(d.get("verdict") in ("strong", "competitive", "needs-work", "trash"), "verdict: bad 'verdict' value")
    fields(r, d, ["one_line"], "verdict")
    for s in items(r, d, "selects", "verdict"):
        fields(r, s, ["text"], "verdict selects")
        cites(r, s.get("claims"), known, "verdict selects")
    bins = items(r, d, "bins", "verdict")
    if bins:
        ids(r, bins, "verdict bins")
    for b in bins:
        fields(r, b, ["text"], "verdict bins")
        r.need(b.get("severity") in SEVERITY, f"bin {b.get('id')}: severity must be fatal, serious or minor")
        cites(r, b.get("claims"), known, f"bin {b.get('id')}", required=False)
    no_hype(r, d, "verdict")


def technical_terms(text):
    """Words a reader takes as a named skill, tool or credential: acronyms, CamelCase, C++, Capitalised mid-sentence."""
    out = set()
    for m in re.finditer(r"[A-Za-z][\w+#./-]*[\w+#]|[A-Z]", text):
        t = m[0]
        before = text[:m.start()].rstrip()
        starts = not before or before[-1] in ".!?:;\n•-–—"
        if re.search(r"[A-Z].*[A-Z]|[a-z][A-Z]|[+#]|[A-Za-z]\d", t) or (t[0].isupper() and not starts):
            out.add(t)
    return out


def numbers(text):
    return set(re.findall(r"(?<![\w.])\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d)", "", text)))


def edits(r, d, run):
    prof, ver = load(run, "profile"), load(run, "verdict")
    reqs = {q["id"] for x in load(run, "roles")["roles"] for q in x["requirements"]}
    known = evidence_ids(prof)
    targets = {b["id"] for b in ver["bins"]} | reqs | {i["id"] for i in prof["issues"]}
    facts = " ".join([c["text"] for c in prof["claims"]] + [u["text"] for u in prof["user_facts"]]
                     + list(strings(prof.get("skills_listed_only", []))))
    corpus = f" {squash(facts)} "
    jds = " " + squash(" ".join({p["url"]: p["text"] for p in load_ledger(run).values()}.values())) + " "
    rows = items(r, d, "edits", "edits")
    if rows:
        ids(r, rows, "edits")
    for e in rows:
        w = f"edit {e.get('id')}"
        act = e.get("action")
        r.need(act in ("add", "remove", "rewrite", "reorder"), f"{w}: bad action")
        fields(r, e, ["target", "why"] + (["after"] if act in ("add", "rewrite") else [])
               + (["before"] if act in ("remove", "rewrite") else []), w)
        cites(r, e.get("basis"), known, w)
        r.need(e.get("addresses"), f"{w}: 'addresses' must name the problem it solves")
        for t in e.get("addresses") or []:
            r.need(t in targets, f"{w}: addresses {t}, which is not a known bin reason, issue or requirement")
        if act not in ("add", "rewrite"):
            continue
        after = str(e.get("after") or "")
        for n in sorted(numbers(after) - numbers(facts)):
            r.need(False, f"{w}: the number {n} is not in the profile or user facts. Ask the user, don't invent it")
        for t in sorted(technical_terms(after)):
            s = squash(t)
            if s and f" {s} " not in corpus:
                if f" {s} " in jds:
                    r.need(False, f"{w}: '{t}' comes from a job description, not the profile (keyword patching)")
                else:
                    r.warn(False, f"{w}: '{t}' is new. Confirm that the evidence supports it")
    for q in items(r, d, "questions", "edits"):
        fields(r, q, ["id", "text"], "question")
    for g in items(r, d, "real_gaps", "edits"):
        fields(r, g, ["text", "work"], "real gap")
        r.need(g.get("effort") in EFFORT, "real gap: effort must be low, mid or high")
    no_hype(r, [e.get("why") for e in rows], "edits")


def posting_problem(p, max_age, today=None):
    """Why a saved posting can't qualify a company, or None."""
    if not p:
        return "the posting was never fetched with postings.py"
    if p.get("closed"):
        return "the posting is closed"
    if datetime.now(timezone.utc) - datetime.fromisoformat(p["checked_at"]) > timedelta(hours=48):
        return "last confirmed live over 48 hours ago. Run postings.py recheck"
    age = age_days(p["first_published"], today)
    if age is None:
        return "no verifiable publish date"
    if age > max_age:
        return f"published {age} days ago, limit is {max_age}"
    if age < -1:
        return "publish date is in the future"
    if len(p["text"]) < 400:
        return "too little description text to judge fit"
    return None


def companies(r, d, run):
    intk, ledger = load(run, "intake"), load_ledger(run)
    rating = {s["role_id"]: s["rating"] for s in load(run, "screening")["screens"]}
    opted = set(intk.get("include_low_roles") or [])
    max_age = intk.get("max_posting_age_days") or config()["max_posting_age_days"]
    rows = items(r, d, "companies", "companies")
    if rows:
        ids(r, rows, "companies")
        names = [squash(x.get("name")) for x in rows]
        r.need(len(set(names)) == len(names), "companies: a company appears twice")
    for x in rows:
        w = f"company {x.get('name')}"
        fields(r, x, ["name", "careers_url", "posting_url", "role_id", "eligibility", "recruiter_note"], w)
        r.need(x.get("group") in intk["counts"], f"{w}: group was not requested")
        ev = x.get("group_evidence")
        r.need(isinstance(ev, dict) and ev.get("text") and ev.get("url"), f"{w}: group_evidence needs text and url")
        problem = posting_problem(ledger.get(x.get("posting_url")), max_age)
        r.need(not problem, f"{w}: does not qualify: {problem}")
        rt = rating.get(x.get("role_id"))
        r.need(rt in ("High", "Mid") or (rt == "Low" and x.get("role_id") in opted),
               f"{w}: role {x.get('role_id')} is rated {rt} and the user did not opt in")
        rec = x.get("recruiter")
        if rec:
            r.need(isinstance(rec, dict) and rec.get("name") and str(rec.get("source_url", "")).startswith("http"),
                   f"{w}: a recruiter needs a name and a source_url, otherwise use null")
    for x in items(r, d, "near_misses", "companies"):
        fields(r, x, ["name", "reason"], "near miss")
    for g, n in intk["counts"].items():
        have = sum(x.get("group") == g for x in rows)
        r.need(have <= n, f"companies: {have} {g} entries, the user asked for {n}")
        if have < n:
            r.need((d.get("shortfall") or {}).get(g), f"companies: {have} of {n} {g}. Explain in shortfall.{g}. Never pad")


def fit(r, d, run):
    known, ledger = evidence_ids(load(run, "profile")), load_ledger(run)
    rows = {c["id"]: c for c in load(run, "companies")["companies"]}
    edit_ids = {e["id"] for e in load(run, "edits")["edits"]}
    r.need(d.get("method") in METHODS, f"fit: method must be one of {METHODS}")
    fits = items(r, d, "fits", "fit")
    r.need(sorted(str(f.get("company_id")) for f in fits) == sorted(rows), "fit: assess every company exactly once")
    for f in fits:
        c = rows.get(f.get("company_id"))
        if not c:
            continue
        w = f"fit {c['name']}"
        r.need(f.get("rating") in RATINGS, f"{w}: rating must be High, Mid or Low")
        r.need(f.get("advice") in ("apply", "apply-with-referral", "fix-first", "skip"), f"{w}: bad 'advice' value")
        fields(r, f, ["advice_reason"], w)
        for g in items(r, f, "why_good", w):
            fields(r, g, ["text"], w)
            cites(r, g.get("claims"), known, f"{w} why_good")
        risks = items(r, f, "rejection_risks", w)
        r.need(risks, f"{w}: name at least one rejection risk")
        risk_ids = ids(r, risks, f"{w} risks")
        jd = squash(ledger.get(c["posting_url"], {}).get("text"))
        for k in risks:
            fields(r, k, ["text"], f"{w} risk")
            r.need(k.get("severity") in SEVERITY, f"{w} risk: bad severity")
            if k.get("jd_quote"):
                r.need(squash(k["jd_quote"]) in jd, f"{w}: jd_quote is not in the posting: '{k['jd_quote'][:70]}'")
        if any(k.get("severity") == "fatal" for k in risks):
            r.need(f.get("rating") == "Low", f"{w}: has a fatal risk, so the rating must be Low")
        helps = items(r, f, "edits_that_help", w)
        for e in helps:
            r.need(e.get("edit_id") in edit_ids, f"{w}: unknown edit {e.get('edit_id')}")
            r.need(e.get("risk_id") in risk_ids, f"{w}: edit must point to one of this company's risks")
            fields(r, e, ["how"], f"{w} edit")
        r.need(helps or f.get("no_edit_helps_reason"), f"{w}: list helpful edits or give no_edit_helps_reason")
    quotes = {k.get("jd_quote") for f in fits for k in f.get("rejection_risks") or []}
    no_hype(r, [s for s in strings(fits) if s not in quotes], "fit")


def audit(r, d, run):
    r.need(d.get("method") in METHODS, f"audit: method must be one of {METHODS}")
    for f in items(r, d, "findings", "audit"):
        fields(r, f, ["where", "text"], "audit finding")
        r.need(f.get("severity") in ("blocker", "note"), "audit finding: severity must be blocker or note")
        r.need(f.get("severity") != "blocker" or f.get("resolution"),
               f"audit: blocker not resolved: {f.get('where')}: {f.get('text')}")


CHECKS = {f.__name__: f for f in (intake, profile, roles, screening, verdict, edits, companies, fit, audit)}


def run_stage(stage, run):
    r = Report()
    d = load(run, stage)
    if not isinstance(d, dict):
        r.need(False, f"{stage}: top level must be an object")
        return r
    try:
        CHECKS[stage](r, d, run)
    except (KeyError, TypeError, AttributeError, IndexError) as e:
        r.need(False, f"{stage}: wrong structure ({type(e).__name__}: {e}). Compare with references/formats.md")
    return r


def main(argv):
    guard()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=STAGES + ["status"])
    ap.add_argument("--run", required=True)
    a = ap.parse_args(argv)
    if a.stage == "status":
        for s in STAGES:
            if not (Path(a.run) / f"{s}.json").exists():
                print(f"NEXT: {s}")
                return 0
            if run_stage(s, a.run).errors:
                print(f"FAILS {s}\nNEXT: fix {s}")
                return 0
            print(f"done  {s}")
        print("NEXT: build the report")
        return 0
    r = run_stage(a.stage, a.run)
    for e in r.errors:
        print(f"ERROR: {e}")
    for w in r.warnings:
        print(f"WARNING: {w}")
    print(f"{a.stage}: {'FAIL' if r.errors else 'PASS'}")
    return 1 if r.errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
