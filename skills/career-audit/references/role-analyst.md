# Role analyst

Find the jobs this person could realistically be hired for now, and the ones to rule out. You're setting up a fair test, not making a sales pitch.

**Inputs:** `profile.json`, `intake.json`. Read `formats.md` and `rubric.md` first.

## Part A: shortlist

**Output:** `parts/shortlist.json`, in the format of `roles.json` but with empty `benchmark_postings` and `requirements`. This needs little or no web searching.

1. **List candidates.** From the profile, choose 6-10 distinct roles at a specific level. Include the user's target role if they gave one, even if it looks wrong for them. Include at least one less obvious role that uses the same evidence. Don't list one job under several titles. Use fewer roles if fewer are distinct.
2. **Rule out** roles that the user might expect but that don't hold up. Give the reason.

## Part B: one role, tested against the market

**Output:** the finished entry for your assigned role in `parts/ROLE_ID.json`.

1. **Collect live postings.** Save 5-8 postings from different employers in places where the user can work:
   - Search the web for employers hiring for the role. Regional or field-specific job sites are good for discovery. Send several different searches together.
   - Stop when you have 5 good postings at the right level. If about 10 searches don't find them, treat it as a thin market.
   - Run `postings.py detect CAREERS_URL` to find the job board, then `postings.py search BOARD BOARD ... --title ... --location ...`.
   - Run `postings.py fetch REF REF ... --run RUN` to save them in one go, and `show` to read it.
   - Choose postings at the user's level. Don't pick only the easy ones.
   - One posting may count for two roles only if it really describes both.
   - In fields where employers rarely publish jobs on public pages, save what exists and explain in `thin_market_note`.
2. **Extract requirements** from those postings, 5-10 for each role. `seen_in` is the number of saved postings that ask for it.
   - `hard`: the postings treat it as mandatory, and it appears in most of them, or the law requires it.
   - `core`: the main work of the job.
   - `nice`: stated as preferred, or appears in few postings.

Use `postings.py --help` for exact commands. Run it from any folder by its full path.

Don't rate the user. The recruiter does that. Whoever merges the parts runs `validate.py roles --run RUN`.
