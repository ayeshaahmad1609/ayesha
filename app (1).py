import streamlit as st

import data as D

_icon = D.pil_image("favicon.png")
st.set_page_config(
    page_title="MardAan | Shop Pakistani. Wear our heritage.",
    page_icon=_icon if _icon else "🧣",
    layout="wide",
    initial_sidebar_state="collapsed",
)

import pages  # noqa: E402  (after set_page_config)
import ui  # noqa: E402

ui.init_state()
ui.inject_css()

lockup = D.pil_image("lockup.png")
if lockup:
    st.logo(lockup, icon_image=_icon, size="large")

if not st.session_state.get("user"):
    ui.PAGES = {}
    nav = st.navigation(
        [st.Page(pages.landing, title="Welcome", icon="🏠", default=True, url_path="welcome")],
        position="hidden",
    )
else:
    n = ui.cart_count()
    P = {
        "home": st.Page(pages.home, title="Home", icon="🏠", default=True, url_path="home"),
        "shoes": st.Page(pages.shoes, title="Shoes", icon="👞", url_path="shoes"),
        "caps": st.Page(pages.caps, title="Caps", icon="🧢", url_path="caps"),
        "waistcoats": st.Page(pages.waistcoats, title="Waistcoats", icon="🧥", url_path="waistcoats"),
        "shawls": st.Page(pages.shawls, title="Shawls", icon="🧣", url_path="shawls"),
        "about": st.Page(pages.about, title="About", icon="ℹ️", url_path="about"),
        "cart": st.Page(pages.cart_page, title=f"Cart ({n})" if n else "Cart", icon="🛒", url_path="cart"),
        "profile": st.Page(pages.profile, title="Profile", icon="👤", url_path="profile"),
        "settings": st.Page(pages.settings, title="Settings", icon="⚙️", url_path="settings"),
    }
    # category pages are looked up by the category name in lower case
    ui.PAGES = P
    nav = st.navigation(list(P.values()), position="top")

# leaving a page closes any open product
if st.session_state.get("_last_page") != nav.url_path:
    st.session_state.pop("view_pid", None)
    st.session_state["_last_page"] = nav.url_path

nav.run()
