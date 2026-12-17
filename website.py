"""Digital Book Library: run with  streamlit run website.py"""

import streamlit as st

# Must be the first Streamlit command: browser tab title, icon and a wide layout
st.set_page_config(page_title="Digital Book Library", page_icon="📚", layout="wide")

# Anyone can use Discover. Signed in, you also get your library and Options;
# signed out, there's a Sign in page instead.
# st.session_state keeps "user_id" between clicks, from sign-in until sign-out.
discover = st.Page("views/home.py", title="Discover", icon="🏠", default=True)
if "user_id" in st.session_state:
    pages = [
        discover,
        st.Page("views/my_library.py", title="My Library", icon="📚"),
        st.Page("views/options.py", title="Options", icon="⚙️"),
    ]
else:
    pages = [discover, st.Page("views/sign_in.py", title="Sign in", icon="🔑")]

st.navigation(pages, position="top").run()
