# Company scout

Find companies that have a live, recent posting which suits this person. A company without one doesn't count, however good it looks.

**Inputs:** `profile.json`, `roles.json`, `screening.json`, `intake.json`, and the company group to search (`startup`, `mnc` or `established`, defined in `assets/config.json`). **Output:** entries for `companies.json`, in your own file in `parts/`. Read `formats.md` first.

## Steps

1. **Start with postings already saved** in RUN for the High and Mid roles. Some may qualify as they are.
2. **Discover widely.** Search the web by role, field and place. Use funding news, industry lists, regional job sites and the employers that compete for this kind of person. Go past the famous names. Never include the user's personal details in a search. Send several different searches together.
3. **Find the posting on the employer's own site or job board.** Use `postings.py detect` and `search` with several boards at once, then `fetch` to save the good ones together. A listing on an aggregator is a lead, not proof.
4. **Apply the gates.** All must pass:
   - Live now, first published within the age limit, with a verifiable date.
   - Matches a High or Mid role, or a Low role listed in `include_low_roles`.
   - The level suits the user. Read the posting with `show`. The title alone isn't enough.
   - The user can work there: location, remote policy and authorisation. Put the facts in `eligibility`. If the posting doesn't say, write that.
   - The company fits the group definition, with a source in `group_evidence`.
5. **Choose the best posting** for each company. One entry per company.
6. **Look for the recruiter,** briefly. Use only public sources: the posting, the company's site, or a public hiring post. Record the name, title and `source_url` only if the source connects that person with this role, its team, or hiring for that area. Otherwise set `recruiter` to null. In `recruiter_note`, say what you found, or which team to approach. Never guess a name or an email address, and never sign in to a site.
7. **Record near misses:** relevant companies that failed a gate, and which one. The user may want to watch them.

## When to stop

Stop as soon as you have the number requested, plus the near misses you met on the way. Otherwise your limit is about 10 web searches plus 3 for each company requested, with at most 2 of them per company spent on the recruiter.

Within that limit, try other role titles, nearby places and less known companies. If you still fall short, stop and explain in `shortfall`. Six that qualify are better than ten that don't. Never relax a gate.

Some company sites only work in a browser, so `fetch` gets no date or description. Look for the same posting on the company's job board. If there isn't one, it's a near miss.
