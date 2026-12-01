import ast
import os
import pandas as pd
import plotly.graph_objects as go
from langchain_core.tools import tool
from plotly.subplots import make_subplots

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "books_1.Best_Books_Ever.csv")
ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")


def _load_data():
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Données introuvables : {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    df = df.drop_duplicates(subset=["bookId"])
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["numRatings"] = pd.to_numeric(df["numRatings"], errors="coerce").fillna(0)
    df["likedPercent"] = pd.to_numeric(df["likedPercent"], errors="coerce")
    df["pages"] = pd.to_numeric(df["pages"], errors="coerce")
    df.loc[(df["pages"] <= 0) | (df["pages"] > 5000), "pages"] = None

    def parse_genres(val):
        if pd.isna(val) or not str(val).strip():
            return []
        val_str = str(val).strip()
        if val_str.startswith("[") and val_str.endswith("]"):
            try:
                res = ast.literal_eval(val_str)
                return [str(x).strip() for x in res if str(x).strip()]
            except Exception:
                pass
        return [g.strip() for g in val_str.split(",") if g.strip()]

    df["genres_list"] = df["genres"].apply(parse_genres)
    df["main_genre"] = df["genres_list"].apply(
        lambda g: g[0] if len(g) > 0 else "Unknown"
    )
    return df


@tool
def make_dashboard(genre_focus: str = "All") -> str:
    """Génère un tableau de bord visuel interactif (distribution des notes et top genres) et l'enregistre dans assets/dashboard.html.

    Args:
        genre_focus: Genre optionnel pour filtrer l'analyse (par défaut 'All').
    """
    try:
        os.makedirs(ASSETS_DIR, exist_ok=True)
        df = _load_data()

        if genre_focus and genre_focus.lower() != "all":
            mask = df["genres_list"].apply(
                lambda gl: any(genre_focus.lower() in g.lower() for g in gl)
            )
            df_filtered = df[mask]
            title_suffix = f" — Focus genre : {genre_focus}"
        else:
            df_filtered = df
            title_suffix = " — Vue Globale"

        if df_filtered.empty:
            return f"Données insuffisantes pour générer le dashboard sur le genre '{genre_focus}'."

        fig = make_subplots(
            rows=1,
            cols=2,
            subplot_titles=(
                "Distribution des notes moyennes",
                "Top genres les plus représentés",
            ),
            horizontal_spacing=0.15,
        )

        # Graphique 1 : Histogramme des notes
        fig.add_trace(
            go.Histogram(
                x=df_filtered["rating"].dropna(),
                nbinsx=40,
                name="Notes",
                marker_color="#4F46E5",
            ),
            row=1,
            col=1,
        )

        # Graphique 2 : Bar chart des genres majeurs
        top_g = (
            df_filtered[df_filtered["main_genre"] != "Unknown"]["main_genre"]
            .value_counts()
            .head(10)
        )
        fig.add_trace(
            go.Bar(
                x=top_g.values,
                y=top_g.index,
                orientation="h",
                name="Genres",
                marker_color="#06B6D4",
            ),
            row=1,
            col=2,
        )

        fig.update_layout(
            title_text=f"Tableau de bord littéraire — Best Books Ever{title_suffix}",
            template="plotly_white",
            showlegend=False,
            height=500,
        )
        fig.update_yaxes(autorange="reversed", row=1, col=2)

        output_path = os.path.join(ASSETS_DIR, "dashboard.html")
        fig.write_html(output_path, include_plotlyjs="cdn")

        return f"Dashboard généré et sauvegardé avec succès dans '{output_path}'."
    except Exception as e:
        return f"Erreur lors de la création du dashboard : {str(e)}"