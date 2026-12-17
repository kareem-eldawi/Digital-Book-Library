"""Options: reading goal, password, signing out and deleting the account."""

from datetime import date

import streamlit as st

from accounts import AccountError, change_password, delete_account, get_reading_goal, set_reading_goal
from ui import STORAGE_FILE, current_user_id

user_id = current_user_id()
username = st.session_state["username"]

st.title("Options")
st.caption(f"Signed in as **{username}**")

if st.button("Sign out"):
    st.session_state.clear()  # forget the account, search results and recommendations
    st.rerun()

st.divider()

# --- Reading goal ---
st.subheader("Reading goal")
goal = get_reading_goal(STORAGE_FILE, user_id)
with st.form("goal_form"):
    new_goal = st.number_input(
        f"Books to finish in {date.today().year} (0 for no goal)",
        min_value=0, max_value=365, step=1, value=goal or 0,
    )
    if st.form_submit_button("Save goal"):
        set_reading_goal(STORAGE_FILE, user_id, int(new_goal) or None)
        st.success("Saved. Your progress shows in My Library.")

# --- Change password ---
st.subheader("Change password")
with st.form("password_form", clear_on_submit=True):
    current = st.text_input("Current password", type="password")
    new = st.text_input("New password (at least 8 characters)", type="password")
    again = st.text_input("Type the new password again", type="password")
    changed = st.form_submit_button("Change password")
if changed:
    if new != again:
        st.error("The two new passwords don't match.")
    else:
        try:
            change_password(STORAGE_FILE, user_id, current, new)
            st.success("Password changed.")
        except AccountError as error:
            st.error(str(error))

# --- Delete account ---
st.subheader("Delete account")
with st.expander("Delete my account and all its books"):
    st.warning("This permanently deletes your account and every book in your library. It can't be undone.")
    with st.form("delete_form"):
        typed = st.text_input(f"Type your username ({username}) to confirm")
        delete = st.form_submit_button("Delete my account", type="primary")
    if delete:
        if typed.strip().lower() == username.lower():
            delete_account(STORAGE_FILE, user_id)
            st.session_state.clear()
            st.rerun()
        else:
            st.error("That doesn't match your username, so nothing was deleted.")
