# Known issues

## ISRCTN recall (next step)

Observed against the live registry on 2026-12-08.

- **100-hit cap.** `search_isrctn` fetches 100 hits (`ISRCTN_FETCH_LIMIT`) and filters
  them locally, so recruiting trials beyond that are never seen. For "epilepsy"
  (880 hits), title/condition matching kept 2 recruiting trials from the first 100 and
  6 from 1000. A 1000-hit fetch took about 40 s and 9 MB, so raising the cap is not
  the fix. Look for server-side status filtering or paging (neither checked yet).
- **Missed CAH trial.** The recruiting study "Understanding the cortisol response to
  stress and improving steroid doses..." names CAH only in its inclusion criteria, so
  title/condition matching dropped it. Inclusion criteria are now matched, which
  recovers it for "CAH". Not covered by that change: the raw query is sent to the
  registry, and "Classic Congenital Adrenal Hyperplasia" returned 0 hits there, while
  "Congenital Adrenal Hyperplasia" returned 18.
- **Trade-off of matching inclusion criteria.** A trial can match on a passing mention
  (for example "HIV-negative volunteers"), and such matches are not ranked below
  title matches. The eligibility assessor is the only later check.
- **Strict matching.** Every identifying word must appear exactly, so spelling variants
  and synonyms ("thalassaemia", "epileptic") do not match.

## ClinicalTrials.gov: wrong conclusions in CAH reports (fix first)

Observed 2026-12-08 in live runs of `tc_003` and `tc_005`. Both passed the eval.

- **Eligible trial missed.** NCT07536269 (recruiting, ages 3 to 47 months) fits the age of
  the 10-month-old in `tc_005`, whose report said no study found could enroll them. The
  tool asks for 5 results with no age filter. The trial ranked 6th of 6 for "Classic
  Congenital Adrenal Hyperplasia" and 24th of 30 without "Classic".
- **False "no New York site".** NCT07159841 lists a New York site among 53, but
  `search_clinical_trials` passes on only the first 3 locations, so the `tc_003` report
  said none was listed.
- **Next step.** Fetch more results and filter by age in code; keep sites matching the
  patient's location, and mark any shortened list as incomplete.

## Supabase updates are still rejected (needs SQL, not code)

Session inserts succeed (verified 2026-12-08). Updates for `report_generated`,
`report_downloaded` and `feedback` fail with `42501 permission denied`. Run in the
Supabase SQL editor, then add it to `migrations/`:

```sql
GRANT SELECT, UPDATE ON public.faro_sessions TO service_role;
```

- Do not add an anonymous select policy: it would expose patients' medical details.
- The feedback buttons still say "Thank you" when the write fails.
- An update that matches no row is not detected.
- Delete the test rows with condition "CONNECTIVITY TEST - delete me".

## Partly pinned dependencies

`crewai` (1.14.2) and `anthropic` (2.18.0) are pinned. `crewai-tools`, `streamlit`,
`supabase` and the rest are not, so a later build can pick up different versions.
A clean install on 2026-12-08 resolved `streamlit` 1.68.0 (local venv then: 1.56.0).
With both pins, that clean install passed the tests; the same versions had completed
one live pipeline run.
