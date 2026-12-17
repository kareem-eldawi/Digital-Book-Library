"""My Library: your books in three tabs, with sorting and the update form on each card."""

from datetime import date

import streamlit as st

from accounts import get_reading_goal
from ui import CARDS_PER_ROW, STATUS_LABELS, STORAGE_FILE, current_user_id, get_library, show_book

main_library = get_library()

st.title("My Library")
st.caption("Your personal reading library")

# --- Yearly reading goal (set in Options) ---
year = date.today().year
goal = get_reading_goal(STORAGE_FILE, current_user_id())
finished = len(main_library.finished_in_year(year))
if goal:
    st.progress(min(finished / goal, 1.0), text=f"{year} reading goal: {finished} of {goal} books")
else:
    st.caption(f"{finished} books finished in {year}. Set a yearly reading goal in Options.")

tab_statuses = ["currently reading", "want to read", "read"]

# --- A count of books in each section ---
metric_cols = st.columns(3)
for col, status in zip(metric_cols, tab_statuses):
    col.metric(STATUS_LABELS[status], len(main_library.filter_by_status(status)))

st.divider()

# --- One tab per status ---
tabs = st.tabs([STATUS_LABELS[s] for s in tab_statuses])

for tab, status in zip(tabs, tab_statuses):
    with tab:
        books = main_library.filter_by_status(status)

        if not books:
            st.info("No books here yet.")
        else:
            tab_options = ["Recently added", "Title A-Z"]
            if status != "want to read":
                tab_options += ["Rating"]

            # A narrow column so the dropdown doesn't stretch across the whole page
            sort_col, _ = st.columns([1, 3])
            sort_choice = sort_col.selectbox("Sort by", tab_options, key=f"sort_{status}")

            if sort_choice == "Recently added":
                books = books[::-1]
            elif sort_choice == "Title A-Z":
                books = sorted(books, key=lambda b: b.title.lower())
            elif sort_choice == "Rating":
                books = sorted(books, reverse=True, key=lambda b: b.rating if b.rating is not None else 0)

            # Cards in a grid: book 0 goes in column 0, book 1 in column 1, book 3 back in column 0...
            cols = st.columns(CARDS_PER_ROW)
            for position, book in enumerate(books):
                with cols[position % CARDS_PER_ROW]:
                    show_book(book, main_library, main_library.books.index(book))
