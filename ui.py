"""Shared pieces of the interface: settings, covers, book cards and the Add control."""

from pathlib import Path

import streamlit as st

from catalogue import book_from_result
from library import Library
from storage import load_library, save_library

STATUSES = ["want to read", "currently reading", "read"]
RATINGS = ["No rating"] + [i / 2 for i in range(1, 11)]

# How each stored status is shown on the page
STATUS_LABELS = {
    "want to read": "Want to Read",
    "currently reading": "Currently Reading",
    "read": "Read",
}

CARDS_PER_ROW = 3

# The database file sits in the project folder, wherever the app is started from
STORAGE_FILE = Path(__file__).with_name("library.db")


# Shown in place of a cover when a book doesn't have one, so every card lines up
NO_COVER = (
    '<div style="width:110px;height:165px;border-radius:4px;margin-bottom:1rem;'
    "background:rgba(237,230,214,0.08);display:flex;align-items:center;"
    'justify-content:center;font-size:0.8rem;opacity:0.6">No cover</div>'
)


def show_cover(url):
    if url:
        st.image(url, width=110)
    else:
        st.markdown(NO_COVER, unsafe_allow_html=True)


def add_control(result, library, widget_id):
    """An "Add to library" button that opens a menu of the three lists, or a note if it's already added.

    Guests (not signed in) get a button that takes them to the Sign in page instead.
    """
    if not is_signed_in():
        if st.button("Sign in to add", key=f"sign_in_{widget_id}", width="stretch"):
            st.switch_page("views/sign_in.py")
        return
    if library.find_by_key(result["key"]):
        st.caption("✓ In your library")
        return
    with st.popover("Add to library", width="stretch"):
        for status in STATUSES:
            if st.button(STATUS_LABELS[status], key=f"add_{status}_{widget_id}", width="stretch"):
                library.add_book(book_from_result(result, status))
                save_user_library(library)
                st.toast(f"Added {result['title']} to {STATUS_LABELS[status]}")
                st.rerun()


def show_result_card(result, library, widget_id):
    """A card for a book from Open Library (a search result or a recommendation), with an Add control."""
    with st.container(border=True):
        show_cover(result["cover_url"])
        st.markdown(f"**{result['title']}**")
        details = result["author"]
        if result["year"]:
            details += f" · {result['year']}"
        st.caption(details)
        if result.get("reason"):
            st.write(result["reason"])

        add_control(result, library, widget_id)


def show_result_grid(results, library, prefix, per_row=CARDS_PER_ROW):
    cols = st.columns(per_row)
    for position, result in enumerate(results):
        with cols[position % per_row]:
            # Keys include the book's ID, so a new search doesn't inherit the last one's choices
            show_result_card(result, library, f"{prefix}_{position}_{result['key']}")


def stars(rating):
    """Turn a rating like 4.5 into '★★★★☆  4.5'."""
    full = int(rating)
    return "★" * full + "☆" * (5 - full) + f"  {rating:g}"


def show_book(book, library, key):
    with st.container(border=True):

        # --- What the card shows ---
        show_cover(book.image)
        st.subheader(book.title)
        st.caption(f"{book.author} · {book.genre} · {STATUS_LABELS[book.status]}")

        if book.rating is not None:
            st.markdown(stars(book.rating))
        else:
            st.caption("Not rated yet")

        if book.review is not None:
            st.write(book.review)

        # --- The update form, tucked away until it's needed ---
        with st.expander("Update"):
            with st.form(key=f"form_{key}"):
                new_status = st.selectbox(
                    "Status",
                    STATUSES,
                    index=STATUSES.index(book.status),
                    format_func=lambda s: STATUS_LABELS[s],
                    key=f"status_{key}",
                )
                new_rating = "No rating"
                new_review = None

                if book.status != "want to read":
                    if book.rating is not None:
                        start = book.rating
                    else:
                        start = "No rating"
                    new_rating = st.select_slider("Rating", RATINGS, value=start, key=f"rating_{key}")

                    if book.review is not None:
                        start_review = book.review
                    else:
                        start_review = ""
                    new_review = st.text_area("Review", value=start_review, key=f"review_{key}")

                saved = st.form_submit_button("Save")

        if saved:
            book.update_status(new_status)
            if new_rating != "No rating":
                book.set_rating(new_rating)
            if new_review is not None:
                cleaned = new_review.strip()
                if cleaned == "":
                    book.write_review(None)
                else:
                    book.write_review(cleaned)

            save_user_library(library)
            st.rerun()


def is_signed_in():
    return "user_id" in st.session_state


def current_user_id():
    """The signed-in account's ID, kept in st.session_state from sign-in until sign-out."""
    return st.session_state["user_id"]


def get_library():
    """Load the signed-in person's library (each page calls this on every run).

    Guests get an empty library: they can browse, but have nothing saved.
    """
    if not is_signed_in():
        return Library()
    return load_library(STORAGE_FILE, current_user_id())


def save_user_library(library):
    save_library(library, STORAGE_FILE, current_user_id())
