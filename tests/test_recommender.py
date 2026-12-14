"""Run from the repository root:  python tests/test_recommender.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from recommender import Recommender  # noqa: E402

engine = Recommender(ROOT / "movies.csv")


def row(title):
    return engine.movies.index[engine.movies["title"] == title][0]


def titles(results):
    return [engine.movies["title"][r["row"]] for r in results]


def test_similar_films_rank_first():
    assert "Toy Story 2" in titles(engine.recommend([[row("Toy Story")]]))


def test_picks_are_never_recommended():
    picks = [[row("Interstellar")], [row("The Notebook")]]
    results = engine.recommend(picks)
    assert len(results) == 8
    assert {"Interstellar", "The Notebook"}.isdisjoint(titles(results))
    assert all(len(r["fit"]) == 2 and all(0 <= f <= 100 for f in r["fit"]) for r in results)


def test_mood_changes_how_well_known_results_are():
    picks = [[row("Inception")]]
    gems, hits = (engine.recommend(picks, popularity=p) for p in (-1.0, 1.0))
    reach = lambda results: sum(engine.movies["reach"][r["row"]] for r in results)
    assert reach(gems) < reach(hits)


def test_no_picks_gives_no_results():
    assert engine.recommend([[], []]) == []


if __name__ == "__main__":
    for name, function in list(globals().items()):
        if name.startswith("test_"):
            function()
            print("passed", name)
