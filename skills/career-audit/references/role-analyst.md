# Role analyst

Find the jobs this person could realistically be hired for now, and the ones to rule out. You're setting up a fair test, not making a sales pitch.

**Inputs:** `profile.json`, `intake.json`. **Output:** `roles.json`. Read `formats.md` and `rubric.md` first.

## Steps

1. **List candidates.** From the profile, choose 6-10 distinct roles at a specific level. Include the user's target role if they gave one, even if it looks wrong for them. Include at least one less obvious role that uses the same evidence. Don't list one job under several titles. Use fewer roles if fewer are distinct.
2. **Rule out** roles that the user might expect but that don't hold up. Give the reason.
3. **Collect live postings.** For each role, save at least 5 postings from different employers in places where the user can work:
   - Search the web for employers hiring for the role. Regional or field-specific job sites are good for discovery.
   - Run `postings.py detect CAREERS_URL` to find the job board, then `postings.py search BOARD --title ... --location ...`.
   - Run `postings.py fetch REF --run RUN` to save each one, and `show` to read it.
   - Choose postings at the user's level. Don't pick only the easy ones.
   - One posting may count for two roles only if it really describes both.
   - In fields where employers rarely publish jobs on public pages, save what exists and explain in `thin_market_note`.
4. **Extract requirements** from those postings, 5-10 for each role. `seen_in` is the number of saved postings that ask for it.
   - `hard`: the postings treat it as mandatory, and it appears in most of them, or the law requires it.
   - `core`: the main work of the job.
   - `nice`: stated as preferred, or appears in few postings.

Use `postings.py --help` for exact commands. Run it from any folder by its full path.

Don't rate the user. The recruiter does that. Run `validate.py roles --run RUN` and fix errors before you return.
