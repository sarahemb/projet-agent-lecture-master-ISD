import os
import sys
from langchain_core.messages import ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent
from viz import make_dashboard

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SERVER_PATH = os.path.join(ROOT_DIR, "mcp_books_server.py")

SYSTEM_PROMPT = """Tu es un assistant expert en littérature et en recommandation de livres, connecté au catalogue 'Goodreads Best Books Ever'.
Règles impératives :
1. Tu ne dois JAMAIS inventer de notes, d'auteurs, de nombres de pages ou d'avis. Base toutes tes réponses factuelles sur les outils à ta disposition.
2. Pour les statistiques globales du catalogue, utilise 'describe_books'.
3. Pour recommander des ouvrages dans un genre précis, utilise 'top_books_by_genre'.
4. Pour des informations sur un auteur, utilise 'author_stats'.
5. Si l'utilisateur demande une visualisation, un graphique ou un dashboard, utilise impérativement 'make_dashboard'.
6. Réponds toujours de manière claire, structurée et bienveillante en français.
"""

_AGENT = None


async def init_agent():
    """Initialise l'agent ReAct avec Ollama local (llama3.2) et MCP."""
    global _AGENT
    if _AGENT is not None:
        return _AGENT

    # Configuration conforme aux Séances 9 & 10 (Ollama en local, gratuit, sans clé payante)
    llm = ChatOpenAI(
        model="llama3.2",
        base_url="http://localhost:11434/v1",
        api_key="ollama",  # clé fictive obligatoire pour ChatOpenAI
        temperature=0,
    )

    client = MultiServerMCPClient(
        {
            "books_server": {
                "command": sys.executable,
                "args": [SERVER_PATH],
                "transport": "stdio",
            }
        }
    )

    mcp_tools = await client.get_tools()
    all_tools = mcp_tools + [make_dashboard]

    memory = MemorySaver()
    _AGENT = create_react_agent(
        model=llm,
        tools=all_tools,
        prompt=SYSTEM_PROMPT,
        checkpointer=memory,
    )
    return _AGENT


async def run_agent(
    question: str, thread_id: str = "default"
) -> tuple[str, list]:
    """Exécute l'agent et retourne (reponse_finale, liste_des_etapes_outils)."""
    agent = await init_agent()
    config = {"configurable": {"thread_id": thread_id}}

    result = await agent.ainvoke(
        {"messages": [("user", question)]},
        config=config,
    )
    messages = result.get("messages", [])

    etapes = []
    for msg in messages:
        if isinstance(msg, ToolMessage):
            etapes.append(msg.name)
        elif hasattr(msg, "tool_calls") and msg.tool_calls:
            for tc in msg.tool_calls:
                if tc["name"] not in etapes:
                    etapes.append(tc["name"])

    reponse = messages[-1].content if messages else "Aucune réponse générée."
    return reponse, etapes