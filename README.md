# Which Films Pay Back Their Budget?

[![Code, tests and evidence](https://github.com/dbechrakis/movie-analytics-data-pipeline/actions/workflows/evidence.yml/badge.svg)](https://github.com/dbechrakis/movie-analytics-data-pipeline/actions/workflows/evidence.yml)

**It depends on which films you look at.** A data pipeline from the TMDB film database to PostgreSQL, tested dbt models and a dashboard, built to measure how one common shortcut distorts the answer.

**[See the two samples side by side](https://dbechrakis.github.io/movie-analytics-data-pipeline/)** · [dbt docs](https://dbechrakis.github.io/movie-analytics-data-pipeline/dbt/)

[![The page: return on budget by genre, for the top earners and for the most-voted films of each year](docs/page.png)](https://dbechrakis.github.io/movie-analytics-data-pipeline/)

## The finding

Most quick analyses take the highest-grossing films. That picks the winners first and then asks who wins.

| Sample | Films | Median ROI | Genres leading on median ROI |
|---|---:|---:|---|
| Top films by revenue | 100 | **5.79** | Comedy, Animation, Family |
| Most-voted films of each year | 429 | **3.25** | Romance, Horror, Drama |

- **Picking by revenue inflates the median ROI by 78%** and reshuffles the genre ranking.
- **The gap holds in every monthly snapshot** since 31 October 2026.
- **Means mislead here.** Horror's mean ROI is 33.6 against a median of 4.41, driven by a few low-budget hits.

ROI here is revenue minus production budget, over budget. It ignores marketing and distribution, so it is not what an investor earns.

## How it works

```mermaid
flowchart LR
    A["TMDB API"] --> B["dlt ingestion"]
    B --> C["PostgreSQL raw"]
    C --> D["dbt staging + tests"]
    D --> E["Analytics mart"]
    E --> F["Streamlit dashboard"]
```

- **Both samples run through the same code,** so the distortion is measured and not only claimed.
- **Every push runs the whole pipeline** on made-up films with planted bad values, and 13 dbt tests check the result.
- **Every month** until December 2026 it reloaded both samples and saved a dated summary in `snapshots/`. The project is finished and archived.

## Run it

```bash
python -m pip install -r requirements.txt && cp .env.example .env   # add a TMDB API key
docker compose up -d                                                 # PostgreSQL
python pipeline.py
(cd dbt && dbt run --profiles-dir . && dbt test --profiles-dir .)
streamlit run app/streamlit_app.py
```

## Limits

- **Films without a reported budget or revenue are dropped,** and they are not a random part.
- **Monthly snapshots repeat mostly the same films,** so they are not independent confirmations.

**Go deeper:** [Full write-up and snapshot series](DETAILS.md) · [Architecture](docs/architecture.md) · [Validation](VALIDATION.md)

<img src="docs/tmdb-logo.svg" alt="TMDB logo" height="16"> This product uses the TMDB API but is not endorsed or certified by TMDB. Data from [The Movie Database](https://www.themoviedb.org/) under the [TMDB API Terms of Use](https://www.themoviedb.org/api-terms-of-use).

Built by [Dimitris Bechrakis](https://github.com/dbechrakis), from MSc coursework at The American College of Greece · see [LICENSING.md](LICENSING.md)
