> The full technical write-up. It was the README until 2026-12-14 and moved here so the README can stay short. Nothing was removed.

# Movie Industry Analytics Data Product

[![Code, tests and evidence](https://github.com/dbechrakis/movie-analytics-data-pipeline/actions/workflows/evidence.yml/badge.svg)](https://github.com/dbechrakis/movie-analytics-data-pipeline/actions/workflows/evidence.yml)

**Result:** Picking films by revenue inflates ROI. Sampling the most-voted films of each year cut the median ROI from 5.79 to 3.25 on one dated live run, with 13 of 13 dbt tests passing.

An end-to-end analytics product that turns TMDB API data into tested analytical models and an interactive decision dashboard.

**Stack:** Python · dlt · PostgreSQL · dbt · Streamlit · Plotly · Docker

![Streamlit dashboard on the 2026-10-05 TMDB snapshot](docs/dashboard-preview.png)

*Taken before 2026-12-22, when the genre chart still ranked by average ROI. It now ranks by median.*

*Screenshot of the running Streamlit dashboard on the TMDB snapshot ingested 2026-10-05, with the default filters (five genres, all decades, at least 100 votes).*

## Decision in 60 seconds

| Question | Evidence available | Decision supported | Boundary |
|---|---|---|---|
| How do reported movie ratings, budgets and revenues vary by genre and release period in a selected TMDB snapshot? | An API-to-PostgreSQL-to-dbt pipeline, explicit quality tests and a filter-aware Streamlit dashboard. | Run the pipeline with a TMDB key, inspect the resulting dashboard and choose segments worth deeper research. | The [2026-10-05 snapshot](#snapshot-results-2026-10-05) is a single dated run. The default discovery sample is revenue-sorted and filtered, so its genre rankings cannot represent the whole industry. Gross ROI is a proxy, not net investor return. |

This repository supplies the reproducible analysis path, the metric definitions and the results of one recorded run. It does not name a winning genre: the snapshot shows what this sample contains, not what the film industry does. [Run the pipeline locally](#run-locally) to produce a fresh snapshot.

## Snapshot results (2026-10-05)

Results from one full run on 2026-10-05 UTC: TMDB ingestion → PostgreSQL 17 → `dbt run` / `dbt test` → Streamlit. The settings were the defaults: 5 discovery pages, `revenue.desc`, at least 50 votes. TMDB data changes over time, so a rerun will produce different numbers.

| Measure | Value |
|---|---|
| Movies ingested (`raw.movies`) / genres (`raw.genres`) | 100 / 19 |
| Movies after dbt staging filters (`analytics.stg_movies`) | 100 (none removed) |
| Genre × decade rows (`analytics.genre_decade_summary`) | 42 rows · 15 genres · 4 decades |
| Release years covered | 1993 to 2026 (1990s: 3 · 2000s: 16 · 2010s: 55 · 2020s: 26) |
| Lowest vote count in the sample | 159 |
| Average TMDB rating, all 100 movies | 7.33 |
| Gross ROI proxy, median / mean | 5.79 / 6.89 |
| Highest reported revenue | *Avengers: Endgame* (2019), $2,925,499,985 |
| Reported revenue across the sample | $121.9 billion |
| dbt tests | 11 of 11 passed (13 tests exist since the later snapshots) |

Average gross ROI proxy by genre for genres with at least 10 movies in the sample. Genres overlap, so a movie can be counted under more than one.

| Genre | Movies | Avg ROI proxy | Avg rating |
|---|---:|---:|---:|
| Animation | 26 | 8.69 | 7.32 |
| Comedy | 25 | 8.28 | 7.20 |
| Drama | 10 | 8.10 | 7.79 |
| Family | 31 | 7.54 | 7.19 |
| Fantasy | 35 | 6.52 | 7.41 |
| Adventure | 80 | 6.40 | 7.28 |
| Action | 52 | 6.25 | 7.31 |
| Science Fiction | 36 | 6.18 | 7.19 |
| Thriller | 10 | 6.18 | 7.21 |

Every movie in this sample reported at least $858 million in revenue, so these figures describe blockbusters only. They are not a representative sample of the film industry. Genres with fewer than 10 movies (War, Mystery, Music, History, Crime, Romance) have higher or lower averages that rest on 1 to 6 films each.

## Business problem

Movie-performance analysis is often built directly on raw API responses, which makes metric definitions, filtering, and repeated analysis inconsistent. This project creates a reproducible path from source data to business-facing analysis so users can investigate:

- which genres show the strongest median gross ROI proxy;
- how ratings vary across release periods;
- how reported production budget relates to reported revenue;
- how conclusions change across genres, decades, and vote-count thresholds.

The product is designed for exploratory decision support, not for claiming causal investment recommendations.

## Solution overview

The system separates ingestion, transformation, testing, and presentation into explicit layers:

```mermaid
flowchart LR
    A["TMDB API"] --> B["dlt ingestion"]
    B --> C["PostgreSQL raw layer"]
    C --> D["dbt staging + tests"]
    D --> E["Analytics mart"]
    E --> F["Streamlit dashboard"]
```

| Layer | Responsibility | Main output |
|---|---|---|
| Ingestion | Extract discovery, movie-detail, and genre data | `raw.movies`, `raw.genres` |
| Staging | Type, clean, filter, and derive movie-level fields | `analytics.stg_movies` |
| Analytics | Aggregate genre × decade performance | `analytics.genre_decade_summary` |
| Quality | Enforce schema and business-rule checks | dbt + Python test results |
| Presentation | Apply consistent filters and surface KPIs/charts | Interactive Streamlit dashboard |

See the [architecture notes](docs/architecture.md) for component boundaries and data contracts.

## Data and metric definitions

The default ingestion requests five TMDB discovery pages sorted by reported revenue and requires at least 50 votes before retrieving movie details. The dbt staging layer then keeps records with:

- a valid title and release date;
- reported budget and revenue of at least $10,000 each (smaller values are TMDB placeholders);
- a rating between 0 and 10.

The key derived metric is:

```text
Gross ROI proxy = (reported revenue - reported production budget) / reported production budget
```

This is **not net investor return**. It excludes marketing, distribution, financing, taxes, and exhibitor revenue sharing. Movies may belong to multiple genres, so genre counts must not be added together as if they were mutually exclusive.

## Sampling profiles

The first snapshot used one profile. A second profile now exists so the revenue bias can be measured instead of only stated. Set `TMDB_SAMPLING` to choose.

| Profile | Which films | What it can and cannot support |
|---|---|---|
| `revenue` (default, used for the 2026-10-05 snapshot) | The highest-grossing films overall, with at least 50 votes. | Ranking by revenue selects on the outcome that the ROI proxy divides by budget, so it inflates ROI. Blockbusters only. |
| `stratified_year` | The most-voted films of each release year, the same number of pages per year. | Votes measure exposure, not revenue, and no year is over-represented. Films without a reported budget or revenue are still dropped by the staging filters, and they are not missing at random, so financial metrics describe only films that report both. |

Each run records how many films the staging filters removed, because that share is the size of the second bias. The [monthly refresh workflow](.github/workflows/refresh-snapshots.yml) loads both profiles, runs the dbt tests and commits a dated summary to `snapshots/`.

### First comparison, 2026-10-31

| | `revenue` | `stratified_year` |
|---|---:|---:|
| Films ingested | 100 | 440 |
| Films after staging filters | 100 | 429 (2.5% dropped) |
| Release years | 1993 to 2026 | 2005 to 2026 |
| Smallest revenue in the sample | $857.6M | $7 |
| Median ROI | 5.79 | 3.25 |
| Mean ROI | 6.85 | 6.46 |
| dbt tests | 13 of 13 | 13 of 13 |

- **The median ROI falls by 44%** when films are no longer picked by revenue. The mean barely moves, because a few very high ratios in the stratified sample pull it up. The mean ROI of Horror is 33.6 and its median is 4.41.
- **Genre rankings change.** Under the revenue profile Animation, Comedy and Family lead on median ROI. Under the stratified profile the leaders by median are Romance, Horror and Drama, and Animation falls to 3.61.
- **The stratified sample is less biased, not unbiased.** It still holds only films with at least 50 votes, and its smallest film has 2,280 votes. Films without a reported budget or revenue are dropped, and a revenue of $7 shows that some reported values are placeholders. At the time of this run the staging filter kept any revenue above zero. A $10,000 floor was added on 2026-11-09 (see below).
- **The two samples also cover different years.** Part of the difference can come from period and not from the sampling rule.
- This is one dated run with no intervals. Treat the direction of the shift as the finding and the exact figures as provisional.

### Snapshot series

The monthly refresh has now written four dated pairs. The table is generated from `snapshots/` by `python -m movie_analytics.snapshot_series --write-readme` and a test checks that it matches.

<!-- snapshot-series:start -->
| Snapshot date | Profile | Films ingested | After staging filters | Median ROI | Mean ROI | dbt tests passed |
|---|---|---:|---:|---:|---:|---:|
| 2026-10-31 | `revenue` | 100 | 100 | 5.79 | 6.85 | 13 of 13 |
| 2026-11-01 | `revenue` | 100 | 100 | 5.79 | 6.85 | 13 of 13 |
| 2026-11-09 | `revenue` | 100 | 100 | 5.79 | 6.85 | 13 of 13 |
| 2026-12-01 | `revenue` | 100 | 100 | 5.79 | 6.85 | 13 of 13 |
| 2026-10-31 | `stratified_year` | 440 | 429 | 3.25 | 6.46 | 13 of 13 |
| 2026-11-01 | `stratified_year` | 440 | 429 | 3.25 | 6.46 | 13 of 13 |
| 2026-11-09 | `stratified_year` | 440 | 428 | 3.25 | 6.47 | 13 of 13 |
| 2026-12-01 | `stratified_year` | 440 | 429 | 3.25 | 6.48 | 13 of 13 |
<!-- snapshot-series:end -->

The two profiles stay apart in every run: the median ROI of the revenue profile is the same to two decimals, and the median of the stratified profile moves by 0.003 between the first and the last snapshot. That says the TMDB sample changes slowly, not that the finding has been replicated. The three snapshots are not independent draws of the film industry.

## Data quality and validation

Quality controls exist at five levels:

1. **dbt schema tests** check identifiers, required fields, and movie-grain uniqueness.
2. **dbt singular tests** reject impossible ratings, non-positive financial values, empty marts, and invalid ROI values.
3. **Python regression tests** verify filtered-summary behavior, duplicate handling, empty inputs, and environment parsing.
4. **Source-response checks** reject malformed discovery results and missing or mismatched movie details before records enter the raw layer.
5. **An end-to-end CI job** starts PostgreSQL, ingests a synthetic TMDB (invented films titled "Synthetic Film"), runs `dbt run` and `dbt test`, builds the snapshot summary and renders the dashboard, for both sampling profiles. It proves that the wiring and the SQL work. It produces no findings.

CI lints application code, validates committed evidence, runs the regression suite and the end-to-end job above on every pull request and push to `main`. CI has no TMDB key, so it never runs live ingestion. [VALIDATION.md](VALIDATION.md) records the local end-to-end run (TMDB → PostgreSQL → dbt → Streamlit) separately from the CI checks. [Design choices and rerun behavior](docs/architecture.md#design-decisions-and-rerun-behavior) spell out the replacement snapshot and partial-failure boundaries.

## Dashboard output

The Streamlit interface provides:

- movie-count, average-rating, and highest-grossing KPIs;
- genre ranking by median gross ROI proxy, with the average on hover;
- average-rating trends by release year;
- budget-versus-revenue exploration on logarithmic scales;
- genre, decade, and minimum-vote filters;
- a filtered genre × decade summary table.

All visible summaries use the active dashboard filters. Metrics that require movie grain deduplicate movies after filtering, preventing multi-genre rows from inflating movie-level KPIs.

## Repository structure

```text
movie-analytics-data-pipeline/
├── app/                        # Streamlit deployment entry point
├── dbt/                        # Staging models, mart, tests, and profile
├── docs/                       # Architecture and dashboard screenshot
├── src/movie_analytics/        # Reusable Python package
│   ├── config.py               # Environment configuration
│   ├── ingestion.py            # TMDB → PostgreSQL pipeline
│   ├── sampling.py             # Sampling profiles as plain data
│   ├── snapshot.py             # Dated JSON summary of the transformed layer
│   ├── metrics.py              # Filter-aware business metrics
│   └── dashboard.py            # Dashboard data access and UI
├── tests/                      # Python regression tests
├── ci/                         # Evidence validation, synthetic TMDB and the end-to-end check
├── snapshots/                  # Dated summaries written by the refresh workflow
├── dashboard.py               # Backward-compatible UI entry point
├── pipeline.py                # Backward-compatible ingestion entry point
├── docker-compose.yml         # Local PostgreSQL service
├── pyproject.toml             # Package metadata
└── requirements.txt           # Runtime dependencies
```

## Run locally

### 1. Create the environment

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

Add a TMDB API key to `.env`. Never commit `.env` or real credentials.

### 2. Start PostgreSQL

```bash
docker compose up -d
```

### 3. Ingest TMDB data

```bash
python pipeline.py
```

### 4. Build and test the analytics layer

```bash
cd dbt
dbt debug --profiles-dir .
dbt run --profiles-dir .
dbt test --profiles-dir .
cd ..
```

### 5. Launch the dashboard

```bash
streamlit run app/streamlit_app.py
```

The previous command, `streamlit run dashboard.py`, remains supported.

### 6. Choose a sampling profile and write a summary

```bash
TMDB_SAMPLING=stratified_year python pipeline.py   # or revenue, the default
(cd dbt && dbt run --profiles-dir . && dbt test --profiles-dir .)
python -m movie_analytics.snapshot                  # writes snapshots/<date>_<profile>.json
```

### 7. Run Python tests

```bash
python -m unittest discover -s tests -v
make pipeline-check   # needs PostgreSQL, uses a synthetic TMDB and no key
```

## Design decisions and limitations

- **Selected sample:** revenue-ranked TMDB discovery pages are not representative of the film industry. The `stratified_year` profile removes the revenue selection but not the missing-financials selection.
- **Reported financials:** missing or inaccurate TMDB budget/revenue values can bias results. Placeholder values are a known TMDB problem: the stratified sample once held a film reporting $7 of revenue, which turns into an absurd ROI. Since 2026-11-09 staging drops any budget or revenue under $10,000 (`min_reported_usd` in `dbt/dbt_project.yml`), the dbt quality test enforces it, and the synthetic CI data plants placeholders to prove they are dropped. The refresh of 2026-11-09, the first with the floor, dropped one stratified film (the $7 one) and left the median ROI at 3.25. Horror's mean of 33.6 against a median of 4.41 survives the floor, so it comes from real low-budget hits, not placeholders. A few very high ratios still dominate genre means, so read the medians.
- **Descriptive analysis:** associations in the dashboard are not causal effects.
- **Replace loading:** each run replaces the raw tables. The dated summaries in `snapshots/` are the only history, and they hold aggregates, not films.
- **Local credentials:** defaults support local Docker use only. Production secrets require a proper secret manager.

## Future improvements

- Add incremental ingestion with freshness and volume monitoring. This needs an explicit rule for deleted and updated films.
- Add a small deployment dataset or hosted database for a persistent public demo.
- Extend the mart with profitability bands and minimum-sample guardrails for rankings.

## Data attribution

<img src="docs/tmdb-logo.svg" alt="TMDB logo" height="16">

This product uses the TMDB API but is not endorsed or certified by TMDB. Movie metadata, ratings, budgets and revenues come from [The Movie Database (TMDB)](https://www.themoviedb.org/). The dashboard shows the same notice. Use of TMDB data is governed by the [TMDB API Terms of Use](https://www.themoviedb.org/api-terms-of-use).

## Context and ownership

Portfolio case study developed from MSc Data Science coursework at **The American College of Greece** and refactored into a professional analytics-product structure. The academic origin is retained for transparency. See [LICENSING.md](LICENSING.md) for the repository's licensing scope.

**Dimitris Bechrakis**

Business Analyst · Commercial Analytics & Experimentation · Applied Data Science
