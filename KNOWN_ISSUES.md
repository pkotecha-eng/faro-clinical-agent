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

### Fix for the missed trial and the site list (not yet implemented)

1. **Search in code**, using the entered condition, and fetch up to 100 results.
2. **Filter by age in code**, before any model sees the trials.
3. **Keep every age-eligible trial**, up to a stated limit, and say in the report if any
   were left out.
4. **Keep the patient's state** when shortening a trial's site list, and mark the list as
   incomplete.

Tests, using saved registry responses: a 6-year-old gets NCT07159841 and a 10-month-old
gets NCT07536269.

## Resolved: Supabase updates were rejected

The `GRANT` in `migrations/002_service_role_grants.sql` was applied, and a production run
on 2026-12-08 logged a row with `report_generated = true`.

Still open:

- The feedback buttons say "Thank you" even when the write fails.
- An update that matches no row is not detected.
- Delete any test rows with condition "CONNECTIVITY TEST - delete me".

## Partly pinned dependencies

`crewai` (1.14.2) and `anthropic` (2.18.0) are pinned. `crewai-tools`, `streamlit`,
`supabase` and the rest are not, so a later build can pick up different versions.
A clean install on 2026-12-08 resolved `streamlit` 1.68.0 (local venv then: 1.56.0).
With both pins, that clean install passed the tests; the same versions had completed
one live pipeline run.
