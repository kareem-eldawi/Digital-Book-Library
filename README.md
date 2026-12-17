# Digital Book Library

A personal reading library web app built with Python and Streamlit. Search millions of books, keep track of what you're reading, rate and review what you've finished, and get AI book recommendations based on your own library.

![The Discover page, with the best-rated books in each genre](screenshots/discover.png)

## Features

- **Optional accounts:** anyone can browse, search and get recommendations as a guest. Create an account to keep your own private library.
- **Discover page** with the best-rated books in each genre, shown in rows.
- **Search Open Library** by title or author, and add any result to Want to Read, Currently Reading or Read, with its cover.
- **AI recommendations** personalised from your library (your ratings, reviews and what you're reading), plus an optional request such as "a short mystery". Each suggestion comes with a one-line reason.
- **Three shelves**: Currently Reading, Want to Read and Read, sortable by recently added, title or rating.
- **Ratings and reviews** in half-star steps for books you've started or finished.
- **Options:** a yearly reading goal with a progress bar, password changes, and account deletion.
- **SQLite storage**, so your library is saved between sessions.

## Screenshots

**Searching Open Library:**

![Search results for Blake Crouch](screenshots/search.png)

**AI recommendations, each with a reason and checked against Open Library:**

![AI recommendations](screenshots/recommendations.png)

## How it works

- **Classes.** `Book` holds one book's details and your relationship with it (status, rating, review), and enforces the rules: ratings from 0.5 to 5 in half steps, and no rating for a book you haven't started. `Library` holds the collection and handles finding, filtering and sorting.
- **Open Library API.** `catalogue.py` sends requests to Open Library's free search API and turns the JSON it returns into tidy results. Real-world data is patchy (missing authors, years and covers, and translated books listed under their original title), so every field has a fallback and the English edition's title and cover are preferred.
- **AI recommendations.** `recommend.py` describes your library in a prompt and asks Claude, through Anthropic's API, for recommendations as JSON. The reply is parsed and checked. Because AI models can suggest books that don't exist, each suggestion is then looked up on Open Library: only books that are found, match, and aren't already in your library are shown. The API key is read from a `.env` file and never appears in the code.
- **Accounts.** `accounts.py` never stores passwords. Each account gets a random salt, and only a PBKDF2 hash of the salt and password is saved; signing in hashes what was typed the same way and compares the results with a constant-time comparison.
- **SQL storage.** `storage.py` saves everything in a SQLite database with two related tables: `users`, and `books`, where each book's `user_id` is a foreign key to its owner. Constraints include `NOT NULL`, case-insensitive `UNIQUE` usernames, and `UNIQUE (user_id, ol_key)` so each person can add a book only once, parameterised queries (`?` placeholders) that prevent SQL injection, and transactions, so a save either completes fully or not at all. A damaged database file is kept as a backup instead of crashing the app, and databases from earlier versions of the app are upgraded automatically, keeping every book.
- **Interface.** The app is built with Streamlit and has two pages: Discover and My Library. Genre rows are cached for a day, so Open Library isn't asked again on every click. Search results and recommendations are kept in `st.session_state`, so they survive Streamlit rerunning the script on every click.

## Run it yourself

Use Python 3.10 or newer. From the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run website.py
```

On Windows, activate the environment with `.venv\Scripts\activate` instead.

Recommendations need an Anthropic API key. Create a file called `.env` in the project folder containing `ANTHROPIC_API_KEY=your-key`. Without one, the app still runs and the AI section is switched off.

To try the classes and storage without the website, run `python -m examples.library_demo`. It uses its own `demo_library.db`, so it never touches your library.

## Project layout

| File | Purpose |
| --- | --- |
| `library.py` | `Book` and `Library` classes: rating rules, finding, filtering and sorting |
| `storage.py` | SQLite tables, saving and loading, upgrades, and damaged-file recovery |
| `catalogue.py` | Open Library search |
| `recommend.py` | AI recommendations: prompt, JSON parsing and checking against Open Library |
| `website.py` | Starts the app and the menu between the two pages |
| `views/home.py` | Discover page: search, AI recommendations and genre rows |
| `views/my_library.py` | My Library page: your books in three tabs |
| `ui.py` | Shared interface pieces: book cards, covers and the Add menu |
| `views/sign_in.py` | Sign-in and create-account page |
| `views/options.py` | Options page: reading goal, password, sign out, delete account |
| `accounts.py` | Accounts: password hashing, sign-in, reading goals, deletion |
| `examples/library_demo.py` | A short demo of the classes and storage |
| `.streamlit/config.toml` | Interface theme |

Accounts and libraries are stored in `library.db`, and your API key in `.env`. Both are excluded from Git. This runs locally on your own computer; a hosted version would need extra protection, such as limits on sign-in attempts.

## About this project

I built this as a learning project to develop my programming skills. I wrote the `Book` and `Library` classes, the original JSON storage (later replaced by SQLite) and its error handling myself. In later stages I used AI tools (Claude) to help write and review much of the code, including the Streamlit interface and pages, the Open Library and AI integration, the SQLite storage and the accounts, and reviewed each part so I can explain how it works.

Possible next steps: a hosted version, and smarter genre detection.
