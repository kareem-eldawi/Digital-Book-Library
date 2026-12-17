"""Sign in, or create an account."""

import streamlit as st

from accounts import AccountError, create_account, sign_in
from ui import STORAGE_FILE


def start_session(user):
    st.session_state["user_id"], st.session_state["username"] = user
    st.rerun()  # rerun so website.py shows the signed-in pages


st.title("📚 Digital Book Library")
st.caption("An account keeps your own library: books you've read, are reading and want to read, "
           "with ratings, reviews and a yearly goal. You can browse Discover without one.")

sign_in_tab, create_tab = st.tabs(["Sign in", "Create account"])

with sign_in_tab:
    with st.form("sign_in_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary")
    if submitted:
        user = sign_in(STORAGE_FILE, username, password)
        if user:
            start_session(user)
        else:
            st.error("Wrong username or password.")

with create_tab:
    with st.form("create_account_form"):
        new_username = st.text_input("Choose a username")
        new_password = st.text_input("Choose a password (at least 8 characters)", type="password")
        confirm = st.text_input("Type the password again", type="password")
        created = st.form_submit_button("Create account", type="primary")
    if created:
        if new_password != confirm:
            st.error("The two passwords don't match.")
        else:
            try:
                start_session(create_account(STORAGE_FILE, new_username, new_password))
            except AccountError as error:
                st.error(str(error))
