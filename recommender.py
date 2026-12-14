"""Find films that suit one viewer, or two viewers at the same time.

Each film is described by its plot summary (TF-IDF) and its genres. A viewer's
taste is the average of the films they picked. Nothing is saved to disk: the
sparse matrices for 10,000 films build in a few seconds.

Try it without the web app:  python recommender.py "Inception" "Titanic"
"""
import sys

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.preprocessing import MultiLabelBinarizer, normalize

TEXT_WEIGHT, GENRE_WEIGHT = 0.6, 0.4
# Plot words that match often but say nothing about taste.
STOP_WORDS = list(ENGLISH_STOP_WORDS | {
    "life", "new", "story", "film", "movie", "man", "woman", "young", "world",
    "years", "year", "old", "time", "day", "finds", "takes", "set", "way", "newly",
    "use", "make", "based", "human"})


class Recommender:
    def __init__(self, path="movies.csv"):
        movies = pd.read_csv(path).fillna({"overview": "", "genre": "", "release_date": ""})
        movies = movies.drop_duplicates("id").reset_index(drop=True)
        movies["genres"] = movies["genre"].apply(
            lambda text: [g.strip() for g in text.split(",") if g.strip()])
        year = movies["release_date"].str[:4]
        movies["label"] = movies["title"] + year.apply(lambda y: f" ({y})" if y else "")
        repeated = movies["label"].duplicated(keep=False)
        movies.loc[repeated, "label"] += " #" + movies.loc[repeated, "id"].astype(str)

        # Weighted rating: 9.0 from 200 votes counts for less than 8.5 from 20,000.
        votes, rating = movies["vote_count"], movies["vote_average"]
        prior = votes.median()
        weighted = (votes * rating + prior * rating.mean()) / (votes + prior)
        movies["quality"] = (weighted - weighted.min()) / (weighted.max() - weighted.min())
        movies["reach"] = votes.rank(pct=True)  # near 0 = little seen, 1 = blockbuster
        self.movies = movies

        vectorizer = TfidfVectorizer(stop_words=STOP_WORDS, max_features=30000, min_df=2)
        self.text = vectorizer.fit_transform(movies["overview"])
        self.terms = vectorizer.get_feature_names_out()
        matrix = MultiLabelBinarizer().fit_transform(movies["genres"]).astype(float)
        self.genres = normalize(matrix)

    def _taste(self, picks):
        """A viewer's average film, as one text vector and one genre vector."""
        text = normalize(np.asarray(self.text[picks].mean(axis=0)))
        genre = normalize(self.genres[picks].mean(axis=0, keepdims=True))
        return text.ravel(), genre.ravel()

    def _why(self, film, picks):
        """Genres shared with the viewer, and the plot words behind the match."""
        taste, _ = self._taste(picks)
        liked = {g for i in picks for g in self.movies["genres"][i]}
        shared = [g for g in self.movies["genres"][film] if g in liked]
        overlap = self.text[film].toarray().ravel() * taste
        words = [str(self.terms[i]) for i in overlap.argsort()[::-1][:3] if overlap[i] > 0]
        return shared, words

    def recommend(self, viewers, count=8, popularity=0.0):
        """viewers: one or two lists of row numbers. popularity: -1 gems, +1 hits."""
        viewers = [list(picks) for picks in viewers if len(picks)]
        if not viewers:
            return []
        picked = [i for picks in viewers for i in picks]

        fits = []
        for picks in viewers:
            text, genre = self._taste(picks)
            fit = TEXT_WEIGHT * (self.text @ text) + GENRE_WEIGHT * (self.genres @ genre)
            fit[picked] = 0
            fits.append(fit / max(fit.max(), 1e-9))  # 1 = this viewer's closest film
        fits = np.array(fits)

        # Lean on the weaker of the two fits, so one viewer cannot dominate.
        together = 0.7 * fits.min(axis=0) + 0.3 * fits.mean(axis=0)
        score = (together
                 + 0.45 * self.movies["quality"].to_numpy()
                 + 0.3 * popularity * (self.movies["reach"].to_numpy() - 0.5))
        score[picked] = -np.inf
        score[together <= 0] = -np.inf

        best = [int(i) for i in np.argsort(score)[::-1][:count] if np.isfinite(score[i])]
        return [{
            "row": i,
            "fit": [int(round(100 * fit[i])) for fit in fits],
            "why": [self._why(i, picks) for picks in viewers],
        } for i in best]


if __name__ == "__main__":
    engine = Recommender()
    titles = engine.movies["title"].str.lower()
    viewers = []
    for name in sys.argv[1:3] or ["Inception"]:
        rows = titles[titles == name.lower()].index
        if rows.empty:
            sys.exit(f"Not in the dataset: {name}")
        viewers.append([rows[0]])
    for result in engine.recommend(viewers):
        print(f"{engine.movies['label'][result['row']]:55} fit {result['fit']}")
