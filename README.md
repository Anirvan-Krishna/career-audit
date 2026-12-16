# career-audit

An agent skill that reviews your resume the way a sceptical recruiter would, then finds companies with live jobs that suit you. It works for any field, in Claude Code, Codex or Cursor.

## What you get

- **Role ratings:** High, Mid or Low for each realistic role, compared with live job postings.
- **Resume verdict:** what can get your resume selected, and what can get it binned.
- **Resume edits:** what to add, remove, rewrite or move, and why. Each edit is based on something you've actually done.
- **Companies:** startups and multinationals (10 of each by default) with a live, recent, relevant posting. You can also ask for other established employers, such as hospitals, schools, public bodies, charities and local firms. Each entry says why you'd suit it, what could get you rejected, and which edits help.

Everything goes into one HTML report, with Markdown copies.

## Quick start

You need [Python 3.10+](https://www.python.org/downloads/), Git, and your own account for Claude Code, Codex or Cursor.

**1. Install the skill**

```
git clone https://github.com/Anirvan-Krishna/career-audit.git
cd career-audit
python install.py --tool claude
```

For another tool, replace `claude` with `codex` or `cursor`. If `python` isn't found, try `python3` or `py`.

**2. Make a private folder for your job search**

Put your resume in it (PDF, Word or text). Keep this folder out of any shared or public repository. On Windows, avoid Documents and Desktop: ransomware protection may stop Python from saving files there. A folder such as `C:\Users\you\career` works.

**3. Open your tool in that folder and start the skill**

| Tool | Type |
|---|---|
| Claude Code | `/career-audit` |
| Codex (start it with `codex --search`) | `$career-audit` |
| Cursor | `/career-audit` |

**4. Answer its questions**

It asks for your resume, where you can work, your work authorisation and your current status. You can also give a target role, a LinkedIn PDF (use "Save to PDF" on your profile), GitHub, ORCID or a portfolio.

It pauses twice: once for you to correct your profile, and once to choose which roles to search.

**5. Open the report**

It's at `career-audit-runs/<name>-<date>/report.html` in your folder.

One short trial, which ended early because no role was a realistic fit, took 18 minutes and used about $4 of model time at API prices. Runs that go on to search for companies take longer.

**Tip:** ask for 3 startups and 3 multinationals the first time. A full run reads many web pages and uses a lot of your plan's allowance.

## Good to know

- It may say that your resume is bad, or that no role rates High. That's intended.
- It may list fewer companies than you asked for. A company counts only if its posting is live and was first published in the last 45 days.
- Ratings are a model's judgement, not odds of getting hired. Check each posting before you apply.
- It names a recruiter only when a public source links them to the job. Often there isn't one.
- If a run is interrupted, start the skill again in the same folder and it will offer to continue.

## Project status

This is an early version. Automated tests pass, and full trial runs in Claude Code are under way. Codex and Cursor support follows their documented formats but hasn't been tested yet.

## Common tasks

| To do this | Run or edit |
|---|---|
| Update | `git pull`, then the install command again |
| Uninstall | `python install.py --tool claude --uninstall` |
| Install for one project only | Add `--project FOLDER` to the install command |
| Stop all runs on your computer | `python skills/career-audit/scripts/control.py stop` (use `start` to undo) |
| Change the posting age limit or company definitions | `skills/career-audit/assets/config.json`, then install again |
| Fix a PDF that can't be read | `pip install pypdf`, or paste the text |
| Run the tests | `python -m unittest discover tests` |

To halt a run at once, press your tool's stop key as well.

## Privacy

- Your resume and reports stay on your computer, apart from what your AI tool sends to its provider to do the work.
- The scripts contact job boards and company sites, plus GitHub, ORCID or Crossref if you give those details.
- The skill tells the model never to put your personal details in a web search.
- Before each step, the skill reads [`status.json`](status.json) from this repository. The owner can use it to switch off every copy, and the skill won't run if it can't read the file. The request doesn't include your name, resume or results.

## License

[MIT](LICENSE)
