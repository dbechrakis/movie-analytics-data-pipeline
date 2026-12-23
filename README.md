# Movie Industry Analytics Pipeline

[![Code, tests and evidence](https://github.com/dbechrakis/movie-analytics-data-pipeline/actions/workflows/evidence.yml/badge.svg)](https://github.com/dbechrakis/movie-analytics-data-pipeline/actions/workflows/evidence.yml)

**Which film genres pay back their budget? It depends on which films you look at.** An end-to-end pipeline from the TMDB API to PostgreSQL, tested dbt models and a Streamlit dashboard, built to measure how a common sampling shortcut distorts the answer.

**[See the two samples side by side](https://dbechrakis.github.io/movie-analytics-data-pipeline/)** · [dbt docs](https://dbechrakis.github.io/movie-analytics-data-pipeline/dbt/)

![Streamlit dashboard on a TMDB snapshot](docs/dashboard-preview.png)

## The finding

Most quick analyses pull the highest-grossing films. That selects on the outcome.

| Sample | Films | Median ROI | Genres leading on median ROI |
|---|---:|---:|---|
| Top films by revenue | 100 | **5.79** | Comedy, Animation, Family |
| Most-voted films of each year | 429 | **3.25** | Romance, Horror, Drama |

- **Picking by revenue inflates the median ROI by 78%** and reshuffles the genre ranking.
- **The gap holds in every dated snapshot since 31 October 2026,** with 13 of 13 dbt tests passing on each.
- **Means mislead here.** Horror's mean ROI is 33.6 against a median of 4.41, driven by a few low-budget hits.

ROI here is a gross proxy: revenue minus production budget, over budget. It ignores marketing and distribution, so it is not investor return.

## How it works

```mermaid
flowchart LR
    A["TMDB API"] --> B["dlt ingestion"]
    B --> C["PostgreSQL raw"]
    C --> D["dbt staging + tests"]
    D --> E["Analytics mart"]
    E --> F["Streamlit dashboard"]
```

- **Two sampling profiles,** switched by one variable (`TMDB_SAMPLING`), so the bias is measured instead of only stated.
- **Quality gates at every layer:** dbt schema and business-rule tests, source-response checks before data lands, and Python regression tests.
- **CI runs the whole pipeline end to end** on a synthetic TMDB with planted placeholder values, for both profiles, on every push.
- **A monthly workflow** reloads both profiles, runs the dbt tests and commits a dated summary to `snapshots/`.

## Run it

```bash
python -m pip install -r requirements.txt && cp .env.example .env   # add a TMDB API key
docker compose up -d                                                 # PostgreSQL
python pipeline.py
(cd dbt && dbt run --profiles-dir . && dbt test --profiles-dir .)
streamlit run app/streamlit_app.py
```

## Limits

- Monthly snapshots of a slowly changing source are not independent replications.
- Films without a reported budget or revenue are dropped, and they are not missing at random.
- Each run replaces the raw tables. Only the dated aggregates in `snapshots/` keep history.

## Go deeper

[Full write-up and snapshot series](DETAILS.md) · [Architecture](docs/architecture.md) · [Validation](VALIDATION.md)

<img src="docs/tmdb-logo.svg" alt="TMDB logo" height="16"> This product uses the TMDB API but is not endorsed or certified by TMDB. Data from [The Movie Database](https://www.themoviedb.org/) under the [TMDB API Terms of Use](https://www.themoviedb.org/api-terms-of-use).

Built by [Dimitris Bechrakis](https://github.com/dbechrakis), from MSc coursework at The American College of Greece · see [LICENSING.md](LICENSING.md)
