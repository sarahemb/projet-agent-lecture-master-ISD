import ast
import os
import pandas as pd
from mcp.server.fastmcp import FastMCP

# 1. Initialisation du serveur MCP
mcp = FastMCP("BooksServer")

# Chemin relatif vers les données
DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "books_1.Best_Books_Ever.csv")
_DF_CACHE = None


def get_data() -> pd.DataFrame:
    """Charge et nettoie les données avec mise en cache mémoire."""
    global _DF_CACHE
    if _DF_CACHE is not None:
        return _DF_CACHE
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Fichier de données introuvable : {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    df = df.drop_duplicates(subset=["bookId"])
    df = df.dropna(subset=["title", "author"])

    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["numRatings"] = (
        pd.to_numeric(df["numRatings"], errors="coerce").fillna(0).astype(int)
    )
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

    _DF_CACHE = df
    return _DF_CACHE


@mcp.tool()
def describe_books() -> str:
    """Retourne un résumé global du catalogue de livres : nombre de titres, note moyenne globale, et liste des 10 genres les plus fréquents."""
    try:
        df = get_data()
        total_books = len(df)
        avg_rating = df["rating"].mean()
        top_genres = (
            df[df["main_genre"] != "Unknown"]["main_genre"]
            .value_counts()
            .head(10)
            .index.tolist()
        )
        return (
            f"Catalogue Goodreads Best Books Ever :\n"
            f"- Nombre total de livres : {total_books:,}\n"
            f"- Note moyenne globale : {avg_rating:.2f} / 5\n"
            f"- Genres principaux les plus fréquents : {', '.join(top_genres)}"
        )
    except Exception as e:
        return f"Erreur lors de la description du dataset : {str(e)}"


@mcp.tool()
def top_books_by_genre(genre: str, n: int = 5, min_ratings: int = 5000) -> str:
    """Recherche les N livres les mieux notés pour un genre littéraire donné, en filtrant sur un nombre minimum d'évaluations pour garantir la fiabilité.

    Args:
        genre: Nom du genre recherché (ex: 'Fantasy', 'Classics', 'Romance', 'Science Fiction').
        n: Nombre de livres à retourner (par défaut 5).
        min_ratings: Nombre minimal d'évaluations requises (par défaut 5000).
    """
    try:
        df = get_data()
        mask_genre = df["genres_list"].apply(
            lambda glist: any(genre.lower() in g.lower() for g in glist)
        )
        filtered = df[mask_genre & (df["numRatings"] >= min_ratings)].copy()

        if filtered.empty:
            return (
                f"Aucun livre trouvé pour le genre '{genre}' avec au moins {min_ratings} évaluations. "
                f"Essayez avec un seuil min_ratings plus bas ou un autre genre."
            )

        top_books = filtered.sort_values(
            by=["rating", "numRatings"], ascending=[False, False]
        ).head(n)

        lignes = [
            f"Top {len(top_books)} livres pour le genre '{genre}' (min {min_ratings} avis) :"
        ]
        for _, row in top_books.iterrows():
            pages_str = (
                f"{int(row['pages'])} pages"
                if pd.notna(row["pages"])
                else "pages inconnues"
            )
            lignes.append(
                f"- « {row['title']} » par {row['author']} | Note: {row['rating']:.2f}/5 "
                f"({int(row['numRatings']):,} avis, {pages_str})"
            )
        return "\n".join(lignes)
    except Exception as e:
        return f"Erreur lors de la recherche par genre : {str(e)}"


@mcp.tool()
def author_stats(author_name: str) -> str:
    """Retourne les statistiques d'un auteur : nombre d'ouvrages au catalogue, note moyenne, total des évaluations et son livre le mieux noté.

    Args:
        author_name: Nom de l'auteur (ex: 'J.K. Rowling', 'Jane Austen', 'Stephen King').
    """
    try:
        df = get_data()
        mask_author = df["author"].str.contains(
            author_name, case=False, na=False, regex=False
        )
        books_author = df[mask_author]

        if books_author.empty:
            return f"Aucun livre trouvé pour l'auteur '{author_name}' dans le catalogue."

        nb_livres = len(books_author)
        note_moyenne = books_author["rating"].mean()
        total_evals = books_author["numRatings"].sum()
        meilleur_livre = books_author.sort_values(
            by=["rating", "numRatings"], ascending=[False, False]
        ).iloc[0]

        return (
            f"Statistiques pour l'auteur « {author_name} » :\n"
            f"- Nombre d'ouvrages référencés : {nb_livres}\n"
            f"- Note moyenne : {note_moyenne:.2f} / 5\n"
            f"- Cumul des évaluations : {int(total_evals):,}\n"
            f"- Ouvrage le mieux noté : « {meilleur_livre['title']} » ({meilleur_livre['rating']:.2f}/5)"
        )
    except Exception as e:
        return (
            f"Erreur lors de la récupération des statistiques de l'auteur : {str(e)}"
        )


if __name__ == "__main__":
    mcp.run()