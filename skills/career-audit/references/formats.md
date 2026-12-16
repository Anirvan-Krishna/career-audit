# File formats

All files are UTF-8 JSON in RUN. The values below only show the shape. Never copy them. Write plain sentences for the user, who will read most of these texts in the report. Address the user as "you".

`method` is always `subagent`, `new-session` or `same-session`.

## intake.json

```json
{"resume_path": "...", "links": {"linkedin_pdf": null, "github": null, "orcid": null, "other": []},
 "target_role": null, "locations": ["..."], "remote_ok": true, "work_authorisation": "...",
 "current_status": "...", "counts": {"startup": 10, "mnc": 10, "established": 0}, "include_low_roles": [], "max_posting_age_days": 45}
```

## profile.json

```json
{"name": "...",
 "summary_facts": {"years_paid_relevant": 0, "highest_qualification": "...", "latest_entry_ends": "YYYY-MM"},
 "claims": [{"id": "C1", "section": "...", "text": "word for word", "source": "resume", "grade": "B", "verified": "unchecked", "note": ""}],
 "skills_listed_only": ["..."],
 "issues": [{"id": "I1", "type": "contradiction", "text": "...", "claims": ["C1"]}],
 "user_facts": [{"id": "U1", "text": "..."}]}
```

- `grade`: A, B, C or D from the rubric. `verified`: `yes`, `no`, `contradicted` or `unchecked`.
- `type`: `contradiction`, `error`, `gap`, `weak-claim` or `formatting`.
- Give listed skills a claim each if you need to cite them.

## roles.json

```json
{"roles": [{"id": "R1", "title": "...", "seniority": "...", "why_considered": "...", "claims": ["C1"],
   "benchmark_postings": ["https://..."], "thin_market_note": null,
   "requirements": [{"id": "R1-q1", "text": "...", "kind": "hard", "seen_in": 4}]}],
 "ruled_out": [{"title": "...", "reason": "..."}]}
```

`benchmark_postings` are the URLs that `postings.py fetch` printed.

## screening.json

```json
{"method": "subagent",
 "screens": [{"role_id": "R1", "rating": "Mid", "first_impression": "...", "summary": "one or two sentences",
   "requirements": [{"req_id": "R1-q1", "met": "partial", "claims": ["C1"], "note": "..."}],
   "strengths": [{"text": "...", "claims": ["C1"]}],
   "gaps": [{"text": "...", "fix": "...", "fix_type": "skill", "effort": "mid"}]}]}
```

## verdict.json

```json
{"method": "subagent", "verdict": "needs-work", "one_line": "...",
 "selects": [{"text": "...", "claims": ["C1"]}],
 "bins": [{"id": "B1", "text": "...", "severity": "serious", "claims": ["C1"]}]}
```

`severity`: `fatal`, `serious` or `minor`.

## edits.json

```json
{"edits": [{"id": "E1", "action": "rewrite", "target": "C1", "before": "...", "after": "...", "why": "...",
   "basis": ["C1", "U1"], "addresses": ["B1"]}],
 "questions": [{"id": "Q1", "text": "...", "answer": null}],
 "real_gaps": [{"text": "...", "work": "...", "effort": "high"}]}
```

- `action`: `add`, `remove`, `rewrite` or `reorder`. `target`: a claim ID, or the name of a section.
- `addresses`: ids of bins, profile issues or role requirements.

## companies.json

```json
{"companies": [{"id": "K1", "name": "...", "group": "startup", "group_evidence": {"text": "...", "url": "https://..."},
   "careers_url": "https://...", "posting_url": "https://...", "role_id": "R1", "eligibility": "...",
   "recruiter": {"name": "...", "title": "...", "source_url": "https://..."}, "recruiter_note": "..."}],
 "near_misses": [{"name": "...", "reason": "...", "url": "https://..."}],
 "shortfall": {"startup": "reason, only if there are fewer than requested"}}
```

`recruiter` is null if none was found. Title, date, location and description come from the saved posting, so don't repeat them.

## fit.json

```json
{"method": "subagent",
 "fits": [{"company_id": "K1", "rating": "Mid", "why_good": [{"text": "...", "claims": ["C1"]}],
   "rejection_risks": [{"id": "X1", "text": "...", "severity": "serious", "jd_quote": "exact words or null"}],
   "edits_that_help": [{"edit_id": "E1", "risk_id": "X1", "how": "..."}], "no_edit_helps_reason": null,
   "advice": "apply-with-referral", "advice_reason": "..."}]}
```

## audit.json

```json
{"method": "subagent", "findings": [{"severity": "blocker", "where": "fit.json K1", "text": "...", "resolution": null}]}
```
