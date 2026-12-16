import json
import os
import re
import sys
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "career-audit"
sys.path[:0] = [str(SKILL / "scripts"), str(ROOT)]
_home = tempfile.TemporaryDirectory()
os.environ["CAREER_AUDIT_HOME"] = _home.name

import control, install, postings, profile_sources, report, validate, web  # noqa: E402

_config = control.config
control.config = lambda: {**_config(), "status_url": ""}  # tests never use the network
TODAY = date.today()
JD = "We need a Payroll Officer who knows Zanthro and can guarantee accuracy. Minimum 3 years in payroll. " * 8


def make_run(folder):
    """A complete valid run for an invented payroll clerk."""
    run = Path(folder)
    for i in range(6):
        postings.save(run, postings.post(f"greenhouse:co{i}:{i}", f"https://co{i}.example/jobs/{i}", "Payroll Officer",
                                         "Leeds", (TODAY - timedelta(days=5)).isoformat(), JD, f"Co {i}"))
    urls = [f"https://co{i}.example/jobs/{i}" for i in range(5)]
    data = {
        "intake": {"resume_path": "r.txt", "locations": ["Leeds"], "work_authorisation": "UK citizen",
                   "current_status": "employed", "counts": {"startup": 1, "mnc": 1}, "include_low_roles": []},
        "profile": {"name": "Test <script>alert(1)</script>", "summary_facts": {"years_paid_relevant": 4},
                    "claims": [{"id": "C1", "section": "Work", "text": "Ran payroll for 120 staff in Sage", "source": "resume",
                                "grade": "A", "verified": "unchecked"}],
                    "issues": [{"id": "I1", "type": "error", "text": "Typo", "claims": ["C1"]}],
                    "user_facts": [{"id": "U1", "text": "Payroll ran monthly"}]},
        "roles": {"roles": [{"id": "R1", "title": "Payroll Officer", "seniority": "Mid", "why_considered": "Same work",
                             "claims": ["C1"], "benchmark_postings": urls,
                             "requirements": [{"id": "R1-q1", "text": "3 years", "kind": "hard", "seen_in": 5},
                                              {"id": "R1-q2", "text": "Zanthro", "kind": "core", "seen_in": 5}]}],
                  "ruled_out": [{"title": "CFO", "reason": "No finance leadership"}]},
        "screening": {"method": "subagent", "screens": [{
            "role_id": "R1", "rating": "Mid", "first_impression": "Relevant", "summary": "Solid, but no Zanthro",
            "requirements": [{"req_id": "R1-q1", "met": "yes", "claims": ["C1"]}, {"req_id": "R1-q2", "met": "no", "claims": []}],
            "strengths": [{"text": "Real payroll", "claims": ["C1"]}],
            "gaps": [{"text": "No Zanthro", "fix": "Take the course", "fix_type": "skill", "effort": "mid"}]}]},
        "verdict": {"method": "subagent", "verdict": "competitive", "one_line": "Good but thin", "selects": [],
                    "bins": [{"id": "B1", "text": "Scale unclear", "severity": "minor", "claims": ["C1"]}]},
        "edits": {"edits": [{"id": "E1", "action": "rewrite", "target": "C1", "before": "Ran payroll for 120 staff in Sage",
                             "after": "Ran monthly payroll for 120 staff in Sage", "why": "Shows the cycle",
                             "basis": ["C1", "U1"], "addresses": ["B1"]}], "questions": [], "real_gaps": []},
        "companies": {"companies": [{"id": "K1", "name": "Co 5", "group": "mnc", "group_evidence": {"text": "9,000 staff", "url": "https://co5.example"},
                                     "careers_url": "https://co5.example/jobs", "posting_url": "https://co5.example/jobs/5",
                                     "role_id": "R1", "eligibility": "On site in Leeds", "recruiter": None, "recruiter_note": "Ask for the payroll team."}],
                      "near_misses": [{"name": "Co 9", "reason": "Closed", "url": "javascript:alert(1)"}], "shortfall": {"startup": "None hiring"}},
        "fit": {"method": "subagent", "fits": [{"company_id": "K1", "rating": "Mid", "why_good": [{"text": "Same scale", "claims": ["C1"]}],
                "rejection_risks": [{"id": "X1", "text": "No Zanthro", "severity": "serious", "jd_quote": "can guarantee accuracy"}],
                "edits_that_help": [], "no_edit_helps_reason": "The gap is a skill", "advice": "apply", "advice_reason": "Close match"}]},
        "audit": {"method": "subagent", "findings": []}}
    for k, v in data.items():
        write(run, k, v)
    return data


def write(run, stage, d):
    (Path(run) / f"{stage}.json").write_text(json.dumps(d), encoding="utf-8")


class RunCase(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.run_dir = Path(t.name)
        self.d = make_run(t.name)

    def errors(self, stage):
        write(self.run_dir, stage, self.d[stage])
        return "\n".join(validate.run_stage(stage, self.run_dir).errors)

    def test_valid_run_passes(self):
        for s in validate.STAGES:
            self.assertEqual(self.errors(s), "", s)

    def test_missing_hard_requirement_caps_at_low(self):
        s = self.d["screening"]["screens"][0]
        s["requirements"][0].update(met="no", claims=[])
        self.assertIn("must be Low", self.errors("screening"))
        s["rating"] = "Low"
        self.assertEqual(self.errors("screening"), "")

    def test_high_needs_core_requirements(self):
        self.d["screening"]["screens"][0]["rating"] = "High"
        self.assertIn("core requirements", self.errors("screening"))

    def test_made_up_evidence_and_hype(self):
        s = self.d["screening"]["screens"][0]
        s["strengths"][0]["claims"] = ["C99"]
        s["summary"] = "A near-certain shortlist"
        e = self.errors("screening")
        self.assertIn("C99", e)
        self.assertIn("near-certain", e)

    def test_keyword_patching_and_invented_numbers(self):
        e = self.d["edits"]["edits"][0]
        e["after"] = "Ran payroll for 120 staff in Sage and Zanthro, cutting errors by 35%"
        got = self.errors("edits")
        self.assertIn("keyword patching", got)
        self.assertIn("number 35", got)

    def test_unfetched_benchmark(self):
        self.d["roles"]["roles"][0]["benchmark_postings"][0] = "https://invented.example/1"
        self.assertIn("never fetched", self.errors("roles"))

    def test_thin_market_needs_note(self):
        x = self.d["roles"]["roles"][0]
        x["benchmark_postings"] = x["benchmark_postings"][:2]
        for q in x["requirements"]:
            q["seen_in"] = 2
        self.assertIn("thin_market_note", self.errors("roles"))
        x["thin_market_note"] = "Hospitals here hire through one portal"
        self.assertEqual(self.errors("roles"), "")

    def test_company_gates(self):
        url = "https://co5.example/jobs/5"
        base = postings.load_ledger(self.run_dir)[url]
        for change, msg in (({"first_published": None}, "no verifiable"), ({"closed": "gone"}, "closed"), ({"text": "x"}, "too little"),
                            ({"first_published": (TODAY - timedelta(days=46)).isoformat()}, "limit is 45")):
            postings.save(self.run_dir, {**base, **change})
            self.assertIn(msg, self.errors("companies"))
        postings.save(self.run_dir, {**base})
        self.assertEqual(self.errors("companies"), "")
        old = {**base, "checked_at": (datetime.now(timezone.utc) - timedelta(hours=60)).isoformat()}
        postings.ledger_path(self.run_dir, url).write_text(json.dumps(old), encoding="utf-8")
        self.assertIn("recheck", self.errors("companies"))

    def test_low_role_needs_opt_in_and_shortfall_is_explained(self):
        self.d["screening"]["screens"][0]["rating"] = "Low"
        write(self.run_dir, "screening", self.d["screening"])
        self.assertIn("did not opt in", self.errors("companies"))
        self.d["intake"]["include_low_roles"] = ["R1"]
        write(self.run_dir, "intake", self.d["intake"])
        self.assertEqual(self.errors("companies"), "")
        self.d["companies"]["shortfall"] = {}
        self.assertIn("Never pad", self.errors("companies"))

    def test_established_employers(self):
        self.d["intake"]["counts"] = {"startup": 0, "mnc": 0, "established": 1}
        self.d["companies"]["companies"][0]["group"] = "established"
        self.d["companies"]["shortfall"] = {}
        for s in ("intake", "companies"):
            self.assertEqual(self.errors(s), "", s)
        self.assertEqual(report.main(["--run", str(self.run_dir)]), 0)
        page = (self.run_dir / "report.html").read_text(encoding="utf-8")
        self.assertIn("Other established employer: 1 of 1 requested", page)
        self.assertNotIn('<option value="startup">', page)

    def test_fit_rules(self):
        f = self.d["fit"]["fits"][0]
        f["rejection_risks"][0].update(severity="fatal", jd_quote="words that are not there")
        f["no_edit_helps_reason"] = None
        e = self.errors("fit")
        for msg in ("must be Low", "not in the posting", "no_edit_helps_reason"):
            self.assertIn(msg, e)

    def test_open_blocker_stops_report(self):
        self.d["audit"]["findings"] = [{"severity": "blocker", "where": "x", "text": "y"}]
        self.assertIn("not resolved", self.errors("audit"))
        self.assertEqual(report.main(["--run", str(self.run_dir)]), 1)
        self.assertFalse((self.run_dir / "report.html").exists())

    def test_bad_structure_is_an_error_not_a_crash(self):
        for s in validate.STAGES:
            for junk in ({}, [], {"roles": [1], "claims": "x", "fits": [{}], "screens": [{}], "edits": [{}], "companies": [{}]}):
                write(self.run_dir, s, junk)
                self.assertTrue(validate.run_stage(s, self.run_dir).errors, s)
                write(self.run_dir, s, self.d[s])

    def test_report_escapes_content(self):
        self.assertEqual(report.main(["--run", str(self.run_dir)]), 0)
        page = (self.run_dir / "report.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("javascript:", page)
        self.assertIn("Co 5", page)
        self.assertIn("Startup: 0 of 1 requested. None hiring", (self.run_dir / "companies.md").read_text(encoding="utf-8"))


class Postings(unittest.TestCase):
    def test_dates(self):
        d = date(2026, 3, 10)
        self.assertEqual(postings.relative_day("Posted Today", d), "2026-03-10")
        self.assertEqual(postings.relative_day("Posted Yesterday", d), "2026-03-09")
        self.assertEqual(postings.relative_day("Posted 9 Days Ago", d), "2026-03-01")
        self.assertIsNone(postings.relative_day("Posted 30+ Days Ago", d))
        self.assertEqual(postings.iso_day("2026-02-03T10:00:00-05:00"), "2026-02-03")
        self.assertEqual(postings.iso_day("February 3, 2026"), "2026-02-03")
        self.assertEqual(postings.iso_day(1770076800000), "2026-02-03")
        for bad in (None, "", "soon", "2026-13-45", True):
            self.assertIsNone(postings.iso_day(bad))

    def test_urls(self):
        u = "0123abcd-0123-0123-0123-0123456789ab"
        for url, want in {
            "https://job-boards.greenhouse.io/acme/jobs/123": ("greenhouse", "acme", "123"),
            "https://boards.greenhouse.io/embed/job_board?for=acme": ("greenhouse", "acme", None),
            f"https://jobs.lever.co/acme/{u}/apply": ("lever", "acme", u),
            f"https://jobs.ashbyhq.com/acme%20co/{u}": ("ashby", "acme co", u),
            "https://apply.workable.com/acme/j/AB12/": ("workable", "acme", "AB12"),
            "https://acme.wd5.myworkdayjobs.com/en-US/Careers/job/Leeds/Clerk_R1?x=1":
                ("workday", "acme.wd5.myworkdayjobs.com/Careers", "/job/Leeds/Clerk_R1"),
            "https://acme.example/careers": None}.items():
            self.assertEqual(postings.parse_url(url), want, url)

    def test_json_ld(self):
        page = '<script type="application/ld+json">{"@graph":[{"@type":"JobPosting","title":"Welder","datePosted":"2026-01-02"}]}</script>'
        self.assertEqual(postings.json_ld_posting(page)["title"], "Welder")
        self.assertIsNone(postings.json_ld_posting('<script type="application/ld+json">{bad</script>'))

    def test_labelled_dates(self):
        self.assertEqual(postings.labelled_day("Date posted\n14 December 2026\nClosing date 3 January 2027"), "2026-12-14")
        self.assertIsNone(postings.labelled_day("Closing date 3 January 2027"))
        self.assertIsNone(postings.labelled_day("Posted 1 May 2026. Similar jobs: posted 2 May 2026"))
        self.assertTrue(postings.CLOSED.search("Job not available - Hub"))

    def test_one_failure_does_not_stop_the_rest(self):
        def work(n):
            if n == 2:
                raise postings.NotLive("gone")
            return n * 10
        got = dict(postings.each(work, [1, 2, 3]))
        self.assertEqual((got[1], got[3]), (10, 30))
        self.assertIsInstance(got[2], postings.NotLive)

    def test_private_addresses_refused(self):
        for url in ("http://127.0.0.1/", "http://169.254.169.254/latest", "file:///etc/passwd", "http://[::1]/"):
            with self.assertRaises(ValueError):
                web.check_public(url)


class Switch(unittest.TestCase):
    def tearDown(self):
        control.stop_file().unlink(missing_ok=True)

    def test_local(self):
        control.main(["stop"])
        with self.assertRaises(control.Stopped):
            control.check(url="")
        with self.assertRaises(SystemExit) as e:
            validate.main(["status", "--run", "x"])
        self.assertEqual(e.exception.code, 3)
        control.main(["start"])
        control.check(url="")

    def test_remote(self):
        control.check(lambda u: {"enabled": True}, "https://x")
        for bad in ({"enabled": False}, {"enabled": "true"}, {}, [], None):
            with self.assertRaises(control.Stopped):
                control.check(lambda u: bad, "https://x")

        def offline(u):
            raise OSError("offline")
        with self.assertRaises(control.Stopped):
            control.check(offline, "https://x")


class Files(unittest.TestCase):
    def test_docx(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "r.docx"
            ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            with zipfile.ZipFile(f, "w") as z:
                z.writestr("word/document.xml", f'<w:document xmlns:w="{ns}"><w:p><w:r><w:t>Ran a </w:t></w:r><w:r><w:t>kitchen</w:t></w:r></w:p></w:document>')
            self.assertEqual(profile_sources.file_text(f), "Ran a kitchen")

    def test_install(self):
        with tempfile.TemporaryDirectory() as t:
            for tool, folder in (("claude", ".claude"), ("codex", ".agents"), ("cursor", ".cursor")):
                dest = install.target(tool, home=t)
                self.assertEqual(dest, Path(t) / folder / "skills" / "career-audit")
                install.install(dest)
                (dest / "stale.txt").write_text("x")
                install.install(dest)
                self.assertTrue((dest / "scripts" / "validate.py").exists())
                self.assertFalse((dest / "stale.txt").exists())
                install.remove(dest)
                self.assertFalse(dest.exists())
                dest.mkdir()
                (dest / "other.txt").write_text("mine")
                with self.assertRaises(SystemExit):
                    install.install(dest)
                self.assertTrue((dest / "other.txt").exists())


class Portability(unittest.TestCase):
    docs = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]

    def test_frontmatter(self):
        text = self.docs[0].read_text(encoding="utf-8")
        head = text.split("---")[1]
        meta = dict(re.findall(r"^([\w-]+): (.+)$", head, re.M))
        self.assertLessEqual(set(meta), {"name", "description", "license", "compatibility", "metadata"})
        self.assertEqual(meta["name"], SKILL.name)
        self.assertLessEqual(len(meta["description"]), 1024)
        self.assertLessEqual(len(meta["compatibility"]), 500)
        self.assertLess(len(text.splitlines()), 500)

    def test_no_tool_specific_instructions(self):
        bad = re.compile(r"claude|codex|cursor|anthropic|openai|subagent_type|AskUserQuestion|WebFetch|TodoWrite|\.agents", re.I)
        for f in self.docs:
            self.assertIsNone(bad.search(f.read_text(encoding="utf-8")), f.name)

    def test_field_neutral(self):
        bad = re.compile(r"machine learning|\bLLMs?\b|\bAI\b|deep learning|software engineer|python developer|kaggle", re.I)
        for f in self.docs + [SKILL / "assets" / "config.json"]:
            self.assertIsNone(bad.search(f.read_text(encoding="utf-8")), f.name)

    def test_links_exist(self):
        for link in re.findall(r"\]\((references/[\w-]+\.md)\)", self.docs[0].read_text(encoding="utf-8")):
            self.assertTrue((SKILL / link).exists(), link)


if __name__ == "__main__":
    unittest.main()
