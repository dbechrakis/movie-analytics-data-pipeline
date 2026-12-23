# Validation record

**Scope of the latest review.** Rerun in the review of 2026-11-14: the unit tests with newly pinned dependencies, and the snapshot series table. Recorded history and not rerun in that review: the TMDB ingestion, the PostgreSQL load and the dbt run and tests, which need a database and a TMDB key. Command: `make check`, then `PYTHONPATH=src python -m movie_analytics.snapshot_series`.

Latest review: 2026-10-30 (UTC). Previous reviews: 2026-10-05, 2026-09-22.

## Live end-to-end run, 2026-10-05

All steps ran in a Linux container with Python 3.11, against live TMDB data and a real PostgreSQL database. The TMDB key came from the environment and was not committed.

| Step | Command | Result |
|---|---|---|
| Database | `docker compose up -d` (`postgres:17`) | Container started; `pg_isready` accepted connections. |
| Dependencies | `pip install -r requirements.txt` | dlt 1.30.0, dbt-core 1.12.5, dbt-postgres 1.11.0, pandas 3.0.6, Streamlit 1.65.0, Plotly 7.1.0. |
| Ingestion | `python pipeline.py` (default `.env.example` settings: 5 pages, `revenue.desc`, `vote_count.gte=50`) | Load package `LOADED` with no failed jobs in about 52 s. `raw.movies` = 100 rows, `raw.genres` = 19 rows. The source-response checks raised no errors. |
| dbt connection | `dbt debug --profiles-dir .` | All checks passed. |
| dbt models | `dbt run --profiles-dir .` | 2 of 2 OK: `analytics.stg_movies` (view, 100 rows) and `analytics.genre_decade_summary` (table, 42 rows). |
| dbt tests | `dbt test --profiles-dir .` | 11 of 11 PASS: 7 schema tests and 4 singular tests. |
| Dashboard | `streamlit run app/streamlit_app.py` | Rendered with no load errors. KPIs under default filters: 100 movies loaded, average rating 7.31, highest grossing *Avengers: Endgame* at $2,925,499,985. |
| Screenshot | Headless Chromium (Playwright) on the running app | Saved as `docs/dashboard-preview.png`. It replaces the earlier illustrative SVG. Retaken after the TMDB logo (`docs/tmdb-logo.svg`) was added to the sidebar; the data is unchanged. |

Cross-checks run directly against PostgreSQL:

- No rows in `raw.movies` have a non-positive budget or revenue. The staging filters removed 0 of 100 movies.
- The bars in the dashboard's genre ROI chart match a SQL aggregation of `stg_movies` × `raw.genres`. For example, Animation has 26 movies with an average ROI of 8.69, and Action has 52 movies with an average ROI of 6.25.
- The README's snapshot tables come from these same queries.

This is one run. TMDB data and rankings change over time, so a rerun will give different figures.

## Sampling profiles and end-to-end check, 2026-10-30

Added `src/movie_analytics/sampling.py`, `snapshot.py`, a `sampling` column through dbt and the dashboard, `ci/fake_tmdb.py` and `ci/pipeline_check.py`. No live TMDB call was made, so there is no new real data.

`ci/pipeline_check.py` ran on a local PostgreSQL 16 with dlt 1.32.0, dbt-core 1.12.6, dbt-postgres and Streamlit 1.66.1 against a synthetic TMDB of 1,860 invented films. For each profile it loaded the raw tables, ran `dbt run` and `dbt test`, built the snapshot summary, and rendered the dashboard through Streamlit's AppTest with no exception and the profile's notice. Results on the synthetic data:

| Profile | Ingested | Kept after staging filters | dbt tests |
|---|---:|---:|---|
| `revenue` (2 pages) | 40 | 40 | all passed |
| `stratified_year` (2015 to 2018, 1 page per year) | 80 | 74 | 13 of 13 passed |

Revenue ranking kept every film because a film with revenue is by construction a film that reports it. The stratified sample lost 7.5% to missing financials. These counts come from invented films and describe the test, not TMDB. The default sample and its figures are unchanged, so the 2026-10-05 results above still hold. The CI workflow runs the same job against `postgres:17`. The local run used PostgreSQL 16, so the CI result is the check on the version the project targets.

Other changes: the staging model passes `sampling` through with an `accepted_values` test (13 dbt tests, up from 11), the dashboard states how the loaded films were selected, and `st.*(use_container_width=True)` became `width="stretch"` with `streamlit>=1.50`.

## CI and regression checks

- `make check` passed: ruff lint, the evidence and syntax check, and the Python regression tests covering filter-aware aggregation, duplicate handling, the empty-input schema and environment parsing.
- CI (`.github/workflows/evidence.yml`) runs the same checks on every pull request. CI has no TMDB key or database, so it does not repeat the live run.

## Not completed

- No persistent hosted dashboard deployment was validated.
- No live scheduled ingestion was run. The refresh workflow needs a TMDB key stored as a repository secret and has not run. Each run replaces the previous raw snapshot.

## Requirements pinned to the versions that resolved on 2026-11-14

- `requirements.txt` held lower bounds only, so a rerun in a later year might not build. It now pins the versions that a clean Python 3.12 environment resolved on 2026-11-14 from those bounds.
- With those versions installed, the 26 unit tests pass. Not rerun: the PostgreSQL load, `dbt run` and `dbt test`, and the dashboard, which need a database and a TMDB key. The pins are therefore verified for the Python tests and not for the full pipeline. The monthly refresh workflow is the first full check.

## The README numbers are now checked, 2026-12-22

- `ci/verify_evidence.py` parsed the files but compared no number. It now rebuilds the README table, the 78% and the Horror figures from the first snapshot of each profile, and checks that every snapshot day has both profiles, the same gap and 13 of 13 dbt tests.
- It found one error: the leading genres by median ROI in the revenue sample are Comedy, Animation, Family, in that order. The README had Animation first, which is the order by mean.
- Not rerun: the pipeline, dbt and the dashboard.

## The median joins the mart, 2026-12-22

- The README says that the mean ROI misleads, but the mart and the dashboard's genre chart showed only the mean. `genre_decade_summary` now has `median_roi` next to `avg_roi`, and the chart ranks genres by the median with the mean on hover.
- `ci/pipeline_check.py` now compares the dbt mart with the dashboard's own pandas table, row by row. Both agree on the two synthetic samples, run locally on PostgreSQL 16 and in CI.
- Not rerun: ingestion from the real TMDB. The dashboard screenshot is from the 2026-10-05 snapshot and still shows the ranking by mean.

## A public page and the dbt docs, 2026-12-23

- `scripts/build_site.py` builds a page from the committed snapshot summaries, and `.github/workflows/pages.yml` publishes it with the dbt docs. It runs again after each monthly snapshot. The docs are generated on the synthetic TMDB, so they show structure and tests, not findings.
- Every column of the mart now has a description. No model, test or snapshot changed.
