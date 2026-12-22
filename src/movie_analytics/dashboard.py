"""Streamlit decision dashboard for the transformed TMDB dataset."""

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

from movie_analytics.metrics import genre_decade_summary


load_dotenv()

TMDB_LOGO = Path(__file__).resolve().parents[2] / "docs" / "tmdb-logo.svg"


def database_url() -> URL:
    """Build an escaped SQLAlchemy URL from environment variables."""
    return URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("POSTGRES_USER", "itc6050"),
        password=os.getenv("POSTGRES_PASSWORD", "itc6050"),
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "movies"),
    )


@st.cache_data(ttl=300)
def load_data() -> pd.DataFrame:
    """Read movie–genre rows from the transformed PostgreSQL layer."""
    engine = create_engine(database_url())

    movies_sql = """
        with expanded as (
            select
                m.movie_id,
                m.title,
                m.release_date,
                m.release_year,
                (floor(m.release_year / 10) * 10)::integer as decade,
                m.budget,
                m.revenue,
                m.vote_average,
                m.vote_count,
                m.popularity,
                m.roi,
                m.sampling,
                jsonb_array_elements_text(m.genre_ids::jsonb)::bigint as genre_id
            from analytics.stg_movies m
        )
        select
            expanded.*,
            g.name as genre_name
        from expanded
        left join raw.genres g
            on expanded.genre_id = g.id
    """

    return pd.read_sql(movies_sql, engine)


ROI_NOTE = (
    "ROI is (reported revenue − production budget) / production budget. It excludes "
    "marketing, distribution and revenue sharing."
)
SAMPLE_NOTICES = {
    "revenue": (
        "This is a revenue-ranked sample of the highest-grossing films. It is not a "
        "representative sample of the film industry, and ranking by revenue inflates ROI. "
    ),
    "stratified_year": (
        "This sample takes the most-voted films of each release year, so it is not chosen by "
        "revenue. Films without a reported budget or revenue are dropped, so financial metrics "
        "describe only films that report both. "
    ),
}


def sample_notice(profile: str) -> str:
    """Caption that states how the loaded films were selected and what ROI means."""
    return SAMPLE_NOTICES.get(profile, "The sampling profile is unknown. ") + ROI_NOTE


def main() -> None:
    """Render the complete interactive dashboard."""
    st.set_page_config(page_title="TMDB Movie Industry Analytics", layout="wide")
    st.title("TMDB Movie Industry Analytics")
    st.caption("TMDB sample explorer · API → PostgreSQL → dbt → dashboard")
    try:
        movie_rows = load_data()
    except Exception as exc:
        st.error("Could not load data. Run the pipeline and dbt models first.")
        st.code("python pipeline.py\ncd dbt && dbt run --profiles-dir . && dbt test --profiles-dir .")
        st.exception(exc)
        st.stop()

    if movie_rows.empty:
        st.warning("No movie rows available after dbt filtering.")
        st.stop()

    st.info(sample_notice(str(movie_rows["sampling"].iloc[0])))

    genres = sorted(movie_rows["genre_name"].dropna().unique().tolist())
    decades = sorted(movie_rows["decade"].dropna().astype(int).unique().tolist())

    with st.sidebar:
        st.header("Filters")
        selected_genres = st.multiselect(
            "Genre", genres, default=genres[: min(5, len(genres))]
        )
        selected_decades = st.multiselect("Decade", decades, default=decades)
        max_vote_count = int(movie_rows["vote_count"].max())
        min_vote_count = st.slider(
            "Minimum vote count",
            min_value=0,
            max_value=max_vote_count,
            value=min(100, max_vote_count),
            step=25,
        )
        st.divider()
        if TMDB_LOGO.exists():
            st.image(str(TMDB_LOGO), width=110)
        st.caption(
            "Data source: [TMDB](https://www.themoviedb.org/). This product uses "
            "the TMDB API but is not endorsed or certified by TMDB."
        )

    filtered = movie_rows[
        movie_rows["genre_name"].isin(selected_genres)
        & movie_rows["decade"].isin(selected_decades)
        & (movie_rows["vote_count"] >= min_vote_count)
    ].copy()

    if filtered.empty:
        st.warning("No movies match the selected filters.")
        st.stop()

    all_movie_level = movie_rows.drop_duplicates("movie_id")
    movie_level = filtered.drop_duplicates("movie_id")
    highest_grossing = movie_level.sort_values("revenue", ascending=False).iloc[0]

    kpi1, kpi2, kpi3 = st.columns(3)
    kpi1.metric("Total movies loaded", f"{all_movie_level['movie_id'].nunique():,}")
    kpi2.metric("Average rating", f"{movie_level['vote_average'].mean():.2f}")
    kpi3.metric(
        "Highest grossing film",
        highest_grossing["title"],
        f"${highest_grossing['revenue']:,.0f}",
    )

    st.divider()
    bar_data = (
        filtered.groupby("genre_name", as_index=False)
        .agg(median_roi=("roi", "median"), avg_roi=("roi", "mean"), films=("movie_id", "nunique"))
        .sort_values("median_roi", ascending=False)
        .head(10)
    )
    trend_data = (
        movie_level.groupby("release_year", as_index=False)
        .agg(avg_rating=("vote_average", "mean"), films=("movie_id", "nunique"))
        .sort_values("release_year")
    )

    left, right = st.columns(2)
    with left:
        st.subheader("Top 10 genres by median ROI")
        st.plotly_chart(
            px.bar(
                bar_data,
                x="median_roi",
                y="genre_name",
                orientation="h",
                color="films",
                hover_data=["avg_roi"],
                labels={"median_roi": "Median ROI", "avg_roi": "Average ROI", "genre_name": "Genre", "films": "Films"},
            ).update_layout(yaxis={"categoryorder": "total ascending"}),
            width="stretch",
        )

    with right:
        st.subheader("Average rating by release year")
        st.plotly_chart(
            px.line(
                trend_data,
                x="release_year",
                y="avg_rating",
                markers=True,
                labels={"release_year": "Release year", "avg_rating": "Average rating"},
            ),
            width="stretch",
        )

    st.subheader("Budget vs revenue")
    st.plotly_chart(
        px.scatter(
            movie_level,
            x="budget",
            y="revenue",
            hover_name="title",
            hover_data=["release_year", "vote_average", "vote_count", "roi"],
            log_x=True,
            log_y=True,
            labels={
                "budget": "Budget (USD, log scale)",
                "revenue": "Revenue (USD, log scale)",
            },
        ),
        width="stretch",
    )

    st.subheader("Genre and decade summary")
    visible_mart = genre_decade_summary(filtered)
    st.dataframe(visible_mart, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
