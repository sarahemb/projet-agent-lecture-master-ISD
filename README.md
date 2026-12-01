# 📚 Assistant d'Analyse Littéraire — Goodreads Best Books Ever

> Un assistant conversationnel intelligent combinant LangGraph, un serveur FastMCP et une interface Streamlit pour explorer, recommander et visualiser les données de plus de 52 000 livres du catalogue Goodreads.

---

## 1. Jeu de données

* **Source :** Dataset *Goodreads Best Books Ever* issu de la plateforme Kaggle (données extraites des listes communautaires Goodreads).
* **Licence :** Domaine Public / CC0 (Open Data).
* **Volumétrie :** 52 478 ouvrages recensés (52 424 après suppression des doublons sur `bookId`), 25 colonnes.
* **Colonnes principales exploitées :**
  * `title` *(string)* : Titre de l'ouvrage.
  * `author` *(string)* : Nom de l'auteur principal ou contributeurs.
  * `rating` *(float)* : Note moyenne sur 5 étoiles attribuée par la communauté.
  * `numRatings` *(int)* : Nombre total d'évaluations enregistrées.
  * `likedPercent` *(float)* : Pourcentage de lecteurs ayant attribué une note favorable (≥ 3 étoiles).
  * `pages` *(int)* : Nombre de pages de l'édition référencée.
  * `genres` *(string / list)* : Tags de genres attribués par les utilisateurs (parsés sous forme de liste).

---

## 2. Questions métier auxquelles le projet répond

1. **Genre & Qualité :** Quels sont les genres littéraires les mieux notés par la communauté, et quels sont les ouvrages incontournables (notes de pointe et grand volume d'avis) dans ces genres ?
2. **Format & Engagement :** Existe-t-il une corrélation entre la longueur d'un livre (nombre de pages) et son appréciation (`likedPercent` / `rating`), ou les lecteurs privilégient-ils les formats plus courts ?
3. **Constance des Auteurs :** Quels sont les auteurs les plus constants dans l'excellence, et quelles sont leurs œuvres majeures recommandées ?

---

## 3. Architecture du système

Le projet repose sur une chaîne locale découplée et sécurisée (zéro API payante) :

![Architecture globale du projet](assets/architecture.png)

* **Interface Streamlit (`app.py`) :** Vue interactive combinant un chat multi-tours et des graphiques Plotly synchronisés.
* **Agent ReAct (`agent.py`) :** Orchestration LangGraph utilisant le modèle local **Llama 3.2** (via Ollama) avec mémoire conversationnelle (`MemorySaver`) indexée par `thread_id`.
* **Serveur d'outils FastMCP (`mcp_books_server.py`) :** Protocole MCP standard sur flux `stdio` exposant trois outils déterministes retournant impérativement des chaînes de caractères (`str`) :
  * `describe_books()` : Statistiques descriptives globales du corpus.
  * `top_books_by_genre(genre, n, min_ratings)` : Filtrage et sélection des meilleurs ouvrages selon les notes et avis.
  * `author_stats(author_name)` : Analyse statistique détaillée de la bibliographie d'un auteur.
* **Générateur Dataviz (`viz.py`) :** Outil LangChain (`make_dashboard`) produisant une figure interactive Plotly à 2 sous-graphiques sauvegardée dans `assets/dashboard.html`.

---

## 4. Installation

### Prérequis

* Python 3.10 ou supérieur.
* [Ollama](https://ollama.com/) installé et fonctionnel.

### Procédure pas à pas

```
1. Installer les dépendances du projet :
   ```bash
   pip install -r requirements.txt

```

1. Télécharger le modèle de langage local avec Ollama :

```
ollama pull llama3.2

```

1. Démarrer le service Ollama (dans un terminal dédié) :

```
ollama serve
```

## 5. Lancement

Pour lancer l'application interactive Streamlit :

```
python -m streamlit run app.py

```

L'interface s'ouvre automatiquement dans le navigateur sur `http://localhost:8501`.

---

## 6. Exemples de questions testées et réponses

### Question 1 : Question simple (1 seul outil)

* **Question :** *« Quels sont les 3 livres les mieux notés dans le genre Fantasy ? »*
* **Outil appelé :** `top_books_by_genre`
* **Réponse de l'agent :**
  1. **"The Way of Kings, Part 2"** de Brandon Sanderson (Note : 4,79/5 — 13 194 avis)
  2. **"Harry Potter Boxed Set, Books 1-5"** de J.K. Rowling (Note : 4,78/5 — 52 749 avis)
  3. **"Words of Radiance"** de Brandon Sanderson (Note : 4,75/5 — 207 369 avis)

---

### Question 2 : Question multi-outils

* **Question :** *« Donne-moi les statistiques de Jane Austen, puis recommande 2 livres du genre Classics. »*
* **Outils appelés :** `author_stats` puis `top_books_by_genre`
* **Réponse de l'agent :**
  * **Statistiques de Jane Austen :** 17 ouvrages référencés, note moyenne de 4,00/5, 5 926 300 évaluations cumulées. Ouvrage le mieux noté : *« Jane Austen: The Complete Collection »* (4,63/5).
  * **Recommandations Classics :**
    1. **"The Complete Calvin and Hobbes"** de Bill Watterson (4,82/5 — 34 893 avis)
    2. **"Harry Potter Boxed Set, Books 1-5"** de J.K. Rowling (4,78/5 — 52 749 avis)

---

### Question 3 : Question de suivi avec mémoire

* **Question :** *« Parmi les informations que tu viens de me donner sur cet auteur, quel est le titre de son meilleur livre ? »*
* **Outil appelé :** Aucun (résolu directement via la mémoire de l'agent `thread_id`)
* **Réponse de l'agent :**

&gt; Le titre de l'ouvrage le mieux noté de Jane Austen est : *« Jane Austen: The Complete Collection »* avec une note de 4,63/5.

---

## 7. Limites connues

1. **Classification communautaire des genres :** Les genres littéraires étant issus de tags attribués librement par les utilisateurs de Goodreads, des œuvres modernes très populaires (comme *Calvin &amp; Hobbes* ou *Harry Potter*) se retrouvent étiquetées en *« Classics »*, créant un décalage avec la définition patrimoniale du genre.
2. **Temps de réponse sur CPU :** L'inférence locale avec `llama3.2` via Ollama sur une machine sans processeur graphique dédié (GPU) prend entre 30 et 60 secondes par échange, notamment sur les requêtes nécessitant plusieurs appels d'outils consécutifs.
3. **Sensibilité à l'orthographe des auteurs :** La recherche par nom d'auteur fonctionne par inclusion textuelle (`in`). Une faute de frappe dans le nom empêchera l'outil de retrouver les données associées.