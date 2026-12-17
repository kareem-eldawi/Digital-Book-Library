"""Discover: search, AI recommendations and the best-rated books in each genre."""

import requests
import streamlit as st

from catalogue import browse_genre, search_books
from recommend import RecommendationError, ai_available, recommend_books
from ui import get_library, is_signed_in, show_result_grid

# The genre rows on this page: Open Library subject name -> heading shown
GENRES = {
    "fantasy": "Fantasy",
    "science_fiction": "Science Fiction",
    "mystery": "Mystery",
    "horror": "Horror",
    "romance": "Romance",
    "historical_fiction": "Historical Fiction",
    "biography": "Biography",
}


# Genre rows change rarely, so keep each one for a day instead of asking
# Open Library again on every click (faster for you, politer to them)
@st.cache_data(ttl=24 * 60 * 60, show_spinner=False)
def load_genre(subject):
    return browse_genre(subject)


main_library = get_library()

st.title("Discover")
st.caption("Find your next book")

if not is_signed_in():
    note_col, button_col = st.columns([4, 1], vertical_alignment="center")
    note_col.info("You're browsing as a guest. Sign in or create an account to keep your own library.")
    if button_col.button("Sign in", type="primary", width="stretch"):
        st.switch_page("views/sign_in.py")

# --- Search Open Library and add books ---
st.subheader("Find a book")
with st.form("search_form"):
    term_col, button_col = st.columns([4, 1], vertical_alignment="bottom")
    term = term_col.text_input("Search by title or author", placeholder="e.g. dark matter blake crouch")
    searched = button_col.form_submit_button("Search", width="stretch")

# Search results are kept in st.session_state, which survives reruns. Without it, clicking
# "Add" (which reruns the script) would wipe the results before the click could be handled.
if searched:
    if term.strip():
        try:
            st.session_state["results"] = search_books(term.strip())
        except requests.RequestException:
            st.session_state["results"] = []
            st.error("Couldn't reach Open Library. Check your connection and try again.")
    else:
        st.session_state["results"] = []

results = st.session_state.get("results", [])

if searched and term.strip() and not results:
    st.info("No books found. Try different words.")

if results:
    show_result_grid(results, main_library, "search")

    if st.button("Clear results"):
        st.session_state["results"] = []
        st.rerun()


# --- AI recommendations, personalised from the library ---
def show_recommendations():
    """The AI form and its results. Only shown when an API key is set."""
    if not is_signed_in():
        st.caption("Describe what you'd like to read. Sign in to get suggestions based on your own library too.")
    with st.form("recommend_form"):
        mood_col, ask_col = st.columns([4, 1], vertical_alignment="bottom")
        mood = mood_col.text_input(
            "What are you in the mood for? (optional)",
            placeholder="e.g. a short mystery, or something like Dark Matter",
        )
        asked = ask_col.form_submit_button("Recommend", width="stretch")

    if asked:
        with st.spinner("Asking the AI, then checking each book on Open Library..."):
            try:
                st.session_state["recommendations"] = recommend_books(main_library, mood)
                if not st.session_state["recommendations"]:
                    st.info("None of the suggestions could be confirmed on Open Library. Try again.")
            except RecommendationError as error:
                st.session_state["recommendations"] = []
                st.error(str(error))

    recommendations = st.session_state.get("recommendations", [])
    if recommendations:
        show_result_grid(recommendations, main_library, "rec")
        if st.button("Clear recommendations"):
            st.session_state["recommendations"] = []
            st.rerun()


st.subheader("Recommended for you")
if ai_available():
    show_recommendations()
else:
    st.caption("AI recommendations are switched off in this version of the app.")

st.divider()

# --- The best-rated books in each genre ---
for subject, heading in GENRES.items():
    st.subheader(heading)
    try:
        books = load_genre(subject)
    except requests.RequestException:
        st.caption("Couldn't load this genre right now.")
        continue
    show_result_grid(books, main_library, f"genre_{subject}", per_row=6)
