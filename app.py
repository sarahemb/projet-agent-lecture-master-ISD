import asyncio
import os
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from agent import run_agent

# Configuration de la page Streamlit
st.set_page_config(
    page_title="Goodreads Book Assistant",
    page_icon="📚",
    layout="wide",
)

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "books_1.Best_Books_Ever.csv")
DASHBOARD_PATH = os.path.join(os.path.dirname(__file__), "assets", "dashboard.html")


def check_ollama_status() -> bool:
    """Vérifie si le service Ollama tourne localement."""
    try:
        res = requests.get("http://localhost:11434/api/tags", timeout=1.5)
        return res.status_code == 200
    except Exception:
        return False


@st.cache_data
def load_preview_data():
    """Charge un aperçu rapide pour les graphiques de l'interface."""
    if os.path.exists(DATA_PATH):
        df = pd.read_csv(DATA_PATH, nrows=10000)
        df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
        df["pages"] = pd.to_numeric(df["pages"], errors="coerce")
        df = df.dropna(subset=["rating"])
        return df
    return None


# ─── SIDEBAR : Contexte et Visuels ───────────────────────────────────────────
with st.sidebar:
    st.header("📚 Goodreads Assistant")
    st.markdown(
        "Assistant conversationnel alimenté par **Llama 3.2** (Ollama), **FastMCP** et **LangGraph**."
    )

    # 1. Vérification du statut Ollama
    if check_ollama_status():
        st.success("✓ Service Ollama connecté")
    else:
        st.error(
            "✗ Service Ollama inaccessible. Lancez `ollama serve` dans votre terminal."
        )

    st.markdown("---")
    st.subheader("📊 Métriques & Graphiques")

    df_preview = load_preview_data()
    if df_preview is not None:
        # Graphique 1 : Distribution des notes
        fig_hist = px.histogram(
            df_preview,
            x="rating",
            nbins=30,
            title="1. Distribution des notes",
            color_discrete_sequence=["#4F46E5"],
        )
        fig_hist.update_layout(margin=dict(l=10, r=10, t=35, b=10), height=230)
        st.plotly_chart(fig_hist, use_container_width=True)

        # Graphique 2 : Relation Pages / Notes
        df_pages = df_preview[
            (df_preview["pages"] > 0) & (df_preview["pages"] < 1500)
        ]
        fig_scatter = px.scatter(
            df_pages.sample(min(800, len(df_pages)), random_state=42),
            x="pages",
            y="rating",
            title="2. Pages vs Notes moyennes",
            color_discrete_sequence=["#06B6D4"],
            opacity=0.6,
        )
        fig_scatter.update_layout(margin=dict(l=10, r=10, t=35, b=10), height=230)
        st.plotly_chart(fig_scatter, use_container_width=True)

    if st.button("🔄 Réinitialiser la conversation"):
        st.session_state.messages = []
        st.session_state.thread_id = f"session_{os.urandom(4).hex()}"
        st.rerun()


# ─── ZONE PRINCIPALE : Chat Conversationnel ──────────────────────────────────
st.title("📖 Assistant d'Analyse Littéraire")
st.caption(
    "Posez des questions sur le catalogue Goodreads (recommandations, statistiques d'auteurs, visualisations)."
)

# Initialisation de la mémoire de session
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Bonjour ! Je suis votre assistant littéraire connecté au catalogue Goodreads. Comment puis-je vous aider aujourd'hui ?",
        }
    ]

if "thread_id" not in st.session_state:
    st.session_state.thread_id = "streamlit_session"

# Affichage de l'historique
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Gestion d'une nouvelle saisie utilisateur
if prompt := st.chat_input(
    "Ex: Recommande-moi 3 pépites de Fantasy, ou donne les stats de Jane Austen..."
):
    # Affichage du message utilisateur
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Réponse de l'agent
    with st.chat_message("assistant"):
        if not check_ollama_status():
            err_msg = "⚠️ Impossible de joindre Ollama. Vérifiez qu'il est bien démarré (`ollama serve`) et réessayez."
            st.error(err_msg)
            st.session_state.messages.append({"role": "assistant", "content": err_msg})
        else:
            with st.spinner("L'agent consulte le catalogue..."):
                try:
                    reponse, etapes = asyncio.run(
                        run_agent(prompt, thread_id=st.session_state.thread_id)
                    )
                    if etapes:
                        with st.expander(f"🛠️ Outils utilisés ({len(etapes)})"):
                            st.write(etapes)
                    st.markdown(reponse)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": reponse}
                    )

                    # Si l'agent a généré un dashboard, on l'affiche ou propose le lien
                    if "make_dashboard" in etapes and os.path.exists(DASHBOARD_PATH):
                        with open(DASHBOARD_PATH, "r", encoding="utf-8") as f:
                            html_content = f.read()
                        st.components.v1.html(html_content, height=520, scrolling=True)
                except Exception as e:
                    err_txt = f"Une erreur est survenue lors de l'exécution de l'agent : {str(e)}"
                    st.error(err_txt)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": err_txt}
                    )