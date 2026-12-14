# 🎬 Movie Night for Two

Most recommenders answer "what is like this film?". This one answers **"what can we both enjoy tonight?"**

Two people each pick up to three films they love. The app finds films that suit both, shows how well each one fits each person, and says why.

![Recommendations for two viewers](images/movie_night_for_two.jpg)

## What it does

- **Two tastes, one list:** the ranking leans on the weaker of the two fits, so one person cannot dominate.
- **Explains every pick:** shared genres and the plot words behind the match.
- **Mood control:** hidden gems, balanced or crowd-pleasers.
- **Solo mode:** leave the second box empty.

![Solo mode](images/solo.jpg)

## How it works

1. **Plot:** each film's summary becomes a TF-IDF vector.
2. **Genre:** each film also gets a genre vector.
3. **Taste:** a viewer's taste is the average of the films they picked.
4. **Fit:** cosine similarity to that taste, 60% plot and 40% genre.
5. **Together:** 70% of the lower fit plus 30% of the average fit.
6. **Ranking:** adds a weighted rating (so a high score from few votes counts for less) and the mood setting.

Similarities are calculated on demand from sparse matrices, so there is no large similarity file to build or store.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Posters need a free [TMDB API key](https://www.themoviedb.org/settings/api). Put it in `.streamlit/secrets.toml`, which Git ignores:

```toml
TMDB_API_KEY = "your key"
```

The app also works without a key, showing titles in place of posters.

From the command line:

```bash
python recommender.py "Interstellar" "The Notebook"
python tests/test_recommender.py
```

## Project files

| File | Purpose |
|---|---|
| `recommender.py` | Scoring engine |
| `app.py` | Streamlit interface |
| `movies.csv` | 10,000 films with plot, genre, rating and votes |
| `tests/` | Engine checks |

## Limitations

- Matching uses only plot summaries and genres, not cast, director or viewing history.
- Plot summaries are short, so genre often decides the result for very different tastes.
- There is no user data, so recommendation accuracy has not been measured.
- The film list is a fixed snapshot.

**Built with:** Python, scikit-learn, pandas, NumPy, Streamlit and the TMDB API.

This product uses the TMDB API but is not endorsed or certified by TMDB.
