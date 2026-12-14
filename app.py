"""Movie Night for Two: films that suit both viewers, with the reason why.

Run:  streamlit run app.py
"""
import html
import os

import requests
import streamlit as st
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from recommender import Recommender

MOODS = {"Hidden gems": -1.0, "Balanced": 0.0, "Crowd-pleasers": 1.0}
NAMES = ["You", "Friend"]

st.set_page_config(page_title="Movie Night for Two", page_icon="🎬", layout="wide")
st.markdown("""
<style>
  .block-container {padding-top: 2.2rem; max-width: 1200px}
  .hero {font-size: 2.3rem; font-weight: 800; line-height: 1.15; margin: 0}
  .sub {color: #9aa4bf; margin: .2rem 0 1.2rem}
  .poster {aspect-ratio: 2/3; width: 100%; border-radius: 12px; object-fit: cover; display: block}
  .blank {display: flex; align-items: center; justify-content: center; text-align: center;
          padding: 1rem; font-weight: 700; background: linear-gradient(150deg,#2a2f4a,#161a2b)}
  .title {font-weight: 700; margin: .55rem 0 0; line-height: 1.25; min-height: 2.5em}
  .meta {color: #9aa4bf; font-size: .82rem; margin-bottom: .35rem}
  .fit {display: flex; align-items: center; gap: .45rem; font-size: .78rem; margin: .15rem 0}
  .fit span:first-child {width: 3.2rem; color: #9aa4bf}
  .bar {flex: 1; height: 6px; border-radius: 3px; background: #262b40; overflow: hidden}
  .bar i {display: block; height: 100%}
  .why {font-size: .78rem; color: #c8cfe4; margin: .4rem 0 1.4rem; min-height: 4.6em}
  .why b {color: #fff}
</style>
""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Reading 10,000 films...")
def load_engine():
    return Recommender()


def api_key():
    try:
        return st.secrets["TMDB_API_KEY"]
    except (KeyError, FileNotFoundError):
        return os.environ.get("TMDB_API_KEY")


@st.cache_resource
def web_session():
    """Retry dropped connections (Windows error 10054)."""
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=Retry(connect=3, backoff_factor=0.5)))
    return session


@st.cache_data(ttl=3600, show_spinner=False)
def poster_url(movie_id):
    key = api_key()
    if not key:
        return None
    try:
        response = web_session().get(f"https://api.themoviedb.org/3/movie/{movie_id}",
                                     params={"api_key": key}, timeout=5)
        response.raise_for_status()
        path = response.json().get("poster_path")
    except (requests.RequestException, ValueError):
        return None
    return f"https://image.tmdb.org/t/p/w500{path}" if path else None


def card(film, result, people):
    title = html.escape(film["title"])
    url = poster_url(int(film["id"]))
    picture = (f'<img class="poster" src="{url}" alt="{title}">' if url
               else f'<div class="poster blank">{title}</div>')
    colours = ["#ff7a59", "#4ea1ff"]
    bars = "".join(
        f'<div class="fit"><span>{NAMES[p]}</span><div class="bar"><i style="width:{value}%;'
        f'background:{colours[p]}"></i></div><span>{value}%</span></div>'
        for p, value in zip(people, result["fit"]))
    reasons = []
    for person, (genres, words) in zip(people, result["why"]):
        parts = []
        if genres:
            parts.append(", ".join(genres))
        if words:
            parts.append("plot: " + ", ".join(words))
        if parts:
            reasons.append(f"<b>{NAMES[person]}:</b> {html.escape(' · '.join(parts))}")
    year = str(film["release_date"])[:4]
    return (f'{picture}<div class="title">{title}</div>'
            f'<div class="meta">{year} · ★ {film["vote_average"]:.1f} · {film["vote_count"]:,} votes</div>'
            f'{bars}<div class="why">{"<br>".join(reasons)}</div>')


engine = load_engine()
labels = engine.movies["label"].tolist()
row_of = {label: row for row, label in enumerate(labels)}

st.markdown('<p class="hero">🎬 Movie Night for Two</p>'
            '<p class="sub">Pick films you each love. Get films that work for both of you, '
            'and see why.</p>', unsafe_allow_html=True)

left, right = st.columns(2)
mine = left.multiselect("Films you love", labels, default=["Interstellar (2014)"], max_selections=3)
theirs = right.multiselect("Films your friend loves (leave empty to search just for you)",
                           labels, default=["The Notebook (2004)"], max_selections=3)
mood = st.radio("Tonight's mood", list(MOODS), index=1, horizontal=True)

viewers = [[row_of[label] for label in chosen] for chosen in (mine, theirs)]
people = [p for p, picks in enumerate(viewers) if picks]
results = engine.recommend(viewers, count=8, popularity=MOODS[mood])

if not results:
    st.info("Choose at least one film to get recommendations.")
else:
    columns = st.columns(4)
    for position, result in enumerate(results):
        film = engine.movies.iloc[result["row"]]
        columns[position % 4].markdown(card(film, result, people), unsafe_allow_html=True)
    st.caption("Fit is relative: 100% would be the closest film in the catalogue to that "
               "person's picks. Posters and film data come from TMDB; this app is not "
               "endorsed or certified by TMDB.")
