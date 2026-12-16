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

## How it works

Your main session runs the audit and hands the judging to separate agents. They see only the files they need, not your hopes or the earlier chat, so their ratings are more independent. Steps shown side by side run at the same time.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 420, "nodeSpacing": 30, "rankSpacing": 36}}}%%
flowchart TD
    START(["Start the skill with your resume"]) --> INTAKE["<b>0. Intake</b><br/>Resume, locations, work rights, status"]
    INTAKE --> PROFILE["<b>1. Profile</b><br/>Split into claims, grade the evidence, find contradictions"]
    PROFILE --> P1{{"<b>Pause:</b> you correct the profile"}}
    P1 --> SHORT["<b>2A. Role analyst</b><br/>Shortlists roles, rules others out"]

    subgraph ROLES["2B. Role research, in parallel"]
        direction LR
        RA["<b>Role analyst</b><br/>Role 1"]
        RB["<b>Role analyst</b><br/>Role 2"]
        RN["<b>Role analyst</b><br/>Role N"]
        RA ~~~ RB ~~~ RN
    end
    SHORT --> ROLES
    ROLES --> REC["<b>3-4. Recruiter</b><br/>Rates every role High, Mid or Low<br/>Gives the resume verdict"]

    REC --> EDITS["<b>5. Resume edits</b><br/>Evidence-based changes, real gaps, open questions"]
    EDITS --> P2{{"<b>Pause:</b> you answer questions and choose roles"}}
    P2 -. "new facts change a requirement" .-> REC
    P2 --> ANY{"Any role to search?"}

    subgraph SEARCH["6. Company search, in parallel"]
        direction LR
        S1["<b>Company scout</b><br/>Startups"]
        S2["<b>Company scout</b><br/>Multinationals"]
        S3["<b>Company scout</b><br/>Other employers, if requested"]
        S1 ~~~ S2 ~~~ S3
    end
    ANY -- "yes" --> SEARCH

    subgraph FIT["7. Company fit, in parallel"]
        direction LR
        F1["<b>Recruiter</b><br/>Companies 1-5"]
        F2["<b>Recruiter</b><br/>Companies 6-10, and so on"]
        F1 ~~~ F2
    end
    SEARCH --> MERGE["Merge, remove duplicates,<br/>explain any shortfall"]
    MERGE --> FIT
    FIT --> AUDIT["<b>8. Auditor</b><br/>Looks for flattery, unsupported claims and bad matches"]
    ANY -- "no" --> AUDIT

    AUDIT --> BLOCK{"Serious problems?"}
    BLOCK -- "yes" --> FIX["Fix at the source and validate again"]
    FIX --> LIVE
    BLOCK -- "no" --> LIVE["Check that postings are still live"]
    LIVE --> REPORT(["<b>report.html</b> and Markdown files"])

    classDef main fill:#e8eef7,stroke:#4a6fa5,color:#14243a
    classDef agent fill:#e5f3ea,stroke:#3d8159,color:#12301f
    classDef you fill:#fdf0d5,stroke:#b07a1e,color:#3d2a06
    class START,INTAKE,PROFILE,EDITS,MERGE,FIX,LIVE,REPORT,ANY,BLOCK main
    class SHORT,RA,RB,RN,REC,S1,S2,S3,F1,F2,AUDIT agent
    classDef group fill:#f7f7f8,stroke:#8a8a94,color:#222226
    class P1,P2 you
    class ROLES,SEARCH,FIT group
```

**Green:** separate agents. **Blue:** your main session. **Yellow:** your input. In a tool without subagents, the green steps run one at a time and the report says so.

### What keeps it honest

Agents make the judgements, and scripts check them. Job facts come from saved postings, not from the model's memory.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 300}}}%%
flowchart LR
    WEB[("Job boards and<br/>company sites")] --> POST["<b>postings.py</b><br/>Loads up to 6 at once"]
    POST --> LEDGER[("<b>Saved postings</b><br/>Text, publish date, live check")]
    LEDGER --> AGENT["<b>Agent</b><br/>Follows its role file<br/>and the rubric"]
    INPUT[("Results of<br/>earlier stages")] --> AGENT
    AGENT --> OUT["Stage result<br/>(JSON)"]
    OUT --> VAL{"<b>validate.py</b>"}
    LEDGER --> VAL
    VAL -- "errors" --> AGENT
    VAL -- "pass" --> NEXT["Next stage"]
    SWITCH["<b>Shutdown switch</b><br/>status.json and local stop"] -. "can block" .-> POST & VAL

    classDef script fill:#e8eef7,stroke:#4a6fa5,color:#14243a
    classDef agent fill:#e5f3ea,stroke:#3d8159,color:#12301f
    classDef data fill:#f1f1f3,stroke:#73737c,color:#222226
    class POST,VAL,SWITCH script
    class AGENT agent
    class WEB,LEDGER,INPUT,OUT,NEXT data
```

`validate.py` rejects, among other things:

- a rating above Low when a hard requirement is missing
- a judgement that cites no evidence from your resume or answers
- a resume edit with a number you never gave, or a skill copied from a job posting
- a company whose posting is closed, undated, older than 45 days, or was never actually loaded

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
