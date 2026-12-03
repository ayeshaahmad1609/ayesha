import base64
import io

import streamlit as st
from PIL import Image

import backend as B
import config
import data as D
import ui


# ----------------------------------------------------------------------------
# Landing: login / register
# ----------------------------------------------------------------------------
def _login_form():
    email = st.text_input("Email", key="li_email")
    pw = st.text_input("Password", type="password", key="li_pw")
    if st.button("Log in", type="primary", width="stretch", key="li_btn"):
        if not B.valid_email(email) or not pw:
            st.error("Enter your email and password.")
        else:
            with st.spinner("Logging in..."):
                res = B.login(email, pw)
            if res.get("ok"):
                st.session_state["user"] = res["user"]
                st.session_state["pw_hash"] = res["hash"]
                st.rerun()
            elif res.get("error") == "bad":
                st.error("Email or password is not correct.")
            else:
                st.error("We could not reach the server. Please try again in a moment.")


def _register_form():
    name = st.text_input("Full name", key="rg_name")
    email = st.text_input("Email", key="rg_email")
    phone = st.text_input("Mobile number (optional)", placeholder="03XX XXXXXXX", key="rg_phone")
    pw = st.text_input("Password (at least 6 characters)", type="password", key="rg_pw")
    pw2 = st.text_input("Confirm password", type="password", key="rg_pw2")
    agree = st.checkbox("I agree to the Terms and Privacy policy", key="rg_agree")
    if st.button("Create my account", type="primary", width="stretch", key="rg_btn"):
        ph = B.normalise_phone(phone) if phone.strip() else ""
        if len(name.strip()) < 3:
            st.error("Please enter your full name.")
        elif not B.valid_email(email):
            st.error("Please enter a valid email address.")
        elif phone.strip() and not ph:
            st.error("Mobile number looks wrong. Use a format like 03001234567.")
        elif len(pw) < 6:
            st.error("Password must be at least 6 characters.")
        elif pw != pw2:
            st.error("The two passwords do not match.")
        elif not agree:
            st.error("Please tick the box to agree to the terms.")
        else:
            with st.spinner("Creating your account..."):
                res = B.register(name, email, ph, pw)
            if res.get("ok"):
                st.session_state["user"] = res["user"]
                st.session_state["pw_hash"] = res["hash"]
                st.rerun()
            elif res.get("error") == "exists":
                st.error("An account with this email already exists. Please log in.")
            else:
                st.error("We could not create the account right now. Please try again.")


def landing():
    ui.hero(
        "Wear your roots.<br>Own your story.",
        "Kaptaan chappals, caps, waistcoats and shawls from Punjab, KPK, Balochistan, Sindh, Gilgit-Baltistan and Kashmir.",
        config.URDU_SLOGAN,
        short=True,
    )
    st.write("")
    left, right = st.columns([1, 1.08], gap="large")
    with left:
        with st.container(key="panel_auth"):
            st.markdown("## Welcome to MardAan")
            st.caption("Log in or create a free account to shop, save your details and track your orders.")
            t1, t2 = st.tabs(["Log in", "Create account"])
            with t1:
                _login_form()
            with t2:
                _register_form()
            st.markdown("<p style='text-align:center;margin:10px 0 4px 0'>or</p>", unsafe_allow_html=True)
            if st.button("Continue as guest", width="stretch", key="guest_btn"):
                st.session_state["user"] = {"guest": True, "name": "Guest", "email": ""}
                st.rerun()
            if B.demo_mode():
                st.caption("Demo mode: accounts and orders are kept temporarily until the shop's Google Sheet is connected.")
    with right:
        st.markdown(
            "<h3 style='margin-top:0'>Everything a Pakistani man wears with pride, in one place</h3>",
            unsafe_allow_html=True,
        )
        data = D.img_bytes("mosaic.jpg")
        if data:
            st.image(data, width="stretch")
    ui.footer()


# ----------------------------------------------------------------------------
# Shared: product detail
# ----------------------------------------------------------------------------
def product_detail(pid):
    p = D.product_by_id(pid)
    if not p:
        st.session_state.pop("view_pid", None)
        st.rerun()
    ui.scroll_top()
    info = D.CATEGORY_INFO[p["category"]]
    if st.button(f"< Back to {info['title']}", key=f"back_{pid}"):
        st.session_state.pop("view_pid", None)
        st.rerun()

    left, right = st.columns([1.15, 1], gap="large")
    with left:
        ui.zoom_viewer(p["images"], height=500)
    with right:
        st.markdown(f"<h1 style='margin:0 0 6px 0;font-size:2rem'>{ui.esc(p['name'])}</h1>", unsafe_allow_html=True)
        chips = f"<span class='chip'>{ui.esc(info['title'])}</span><span class='chip'>{ui.esc(p['region'])}</span>"
        if p["customizable"]:
            chips += "<span class='chip gold'>Customizable</span>"
        st.markdown(f"<div class='chips'>{chips}</div>", unsafe_allow_html=True)
        old = f"<span class='old' style='font-size:1.1rem'>{ui.rs(p['price'])}</span>" if p["discount"] else ""
        badge = f"<span class='badge'>{p['discount']}% off, you save {ui.rs(p['price'] - p['sale'])}</span>" if p["discount"] else ""
        st.markdown(
            f"<div class='price-row'><span class='price-big'>{ui.rs(p['sale'])}</span>{old}{badge}</div>",
            unsafe_allow_html=True,
        )
        st.write(p["short"])

        c1, c2 = st.columns(2)
        size = c1.selectbox("Size" if len(p["sizes"]) > 1 else "Size (one size)", p["sizes"], key=f"sz_{pid}")
        color = c2.selectbox("Colour", p["colors"], key=f"cl_{pid}")
        qty = st.number_input("Quantity", 1, config.MAX_QTY_PER_ITEM, 1, key=f"qt_{pid}")

        custom = {}
        if p["customizable"]:
            with st.expander("Customize this product"):
                fee = f"Rs {config.CUSTOMIZATION_FEE:,}" if config.CUSTOMIZATION_FEE else "free"
                st.markdown(
                    f"<div class='note'>Fill in only what you want changed. Customization costs {fee} per item "
                    f"and takes {config.CUSTOMIZATION_DAYS}. Customised items cannot be returned.</div>",
                    unsafe_allow_html=True,
                )
                for label, _ in D.CUSTOM_OPTIONS[p["category"]]:
                    val = st.text_input(label, key=f"cu_{pid}_{label}")
                    if val.strip():
                        custom[label] = val.strip()
                if st.checkbox("Gift wrap with a note", key=f"gw_{pid}"):
                    note = st.text_input("Gift note", key=f"gn_{pid}")
                    custom["Gift wrap"] = note.strip() or "Yes"

        total = p["sale"] * int(qty) + (config.CUSTOMIZATION_FEE * int(qty) if custom else 0)
        st.markdown(f"<div class='sum'>Item total: <b>{ui.rs(total)}</b> &nbsp;(delivery calculated at checkout)</div>", unsafe_allow_html=True)
        st.write("")
        b1, b2 = st.columns(2)
        item = {"pid": pid, "size": size, "color": color, "qty": int(qty), "custom": custom}
        if b1.button("Add to cart", width="stretch", key=f"add_{pid}"):
            ui.cart().append(item)
            st.session_state["cart_step"] = "cart"
            st.toast("Added to your cart")
        if b2.button("Buy now", type="primary", width="stretch", key=f"buy_{pid}"):
            ui.cart().append(item)
            st.session_state["cart_step"] = "cart"
            st.switch_page(ui.PAGES["cart"])

        with st.expander("Description", expanded=True):
            st.write(p["long"])
            st.caption("Available sizes: " + ", ".join(p["sizes"]) + "   |   Colours: " + ", ".join(p["colors"]))
        with st.expander("Delivery and payment"):
            st.write(
                f"Payment is **Cash on Delivery**: you pay the rider when your parcel arrives. "
                f"Delivery takes {config.DELIVERY_DAYS_CITY} in main cities and {config.DELIVERY_DAYS_OTHER} elsewhere. "
                f"Delivery costs {ui.rs(config.DELIVERY_CHARGE)}, and is free on orders of {ui.rs(config.FREE_DELIVERY_ABOVE)} or more."
            )
        with st.expander("Returns and exchange"):
            st.write(
                f"If the size does not fit or the item has a fault, contact us within {config.RETURN_DAYS} days of delivery "
                "and we will arrange an exchange. Items must be unused and in their original condition. Customised items cannot be returned."
            )

    others = [x for x in D.load_products() if x["category"] == p["category"] and x["id"] != pid][:4]
    if others:
        ui.section_title("You may also like")
        ui.product_grid(others, "rel", cols=4)
    ui.footer()


# ----------------------------------------------------------------------------
# Home
# ----------------------------------------------------------------------------
def home():
    if st.session_state.get("view_pid"):
        return product_detail(st.session_state["view_pid"])
    ui.top_strip()
    ui.hero(
        "Shop Pakistani.<br>Wear our heritage.",
        "Heritage menswear from every corner of Pakistan, at fair prices with real discounts.",
        config.URDU_SLOGAN,
    )
    ui.section_title("Shop by category", "Pick a collection and explore.")
    cols = st.columns(4, gap="medium")
    prods = D.load_products()
    for col, cat in zip(cols, D.CATEGORIES):
        info = D.CATEGORY_INFO[cat]
        first = next(p for p in prods if p["category"] == cat)
        with col, st.container(key=f"tile_{cat}"):
            data = D.img_bytes(first["thumb"])
            if data:
                st.image(data, width="stretch")
            st.markdown(
                f"<div class='pname' style='min-height:0;border-top:4px solid {info['color']};padding-top:8px'>{ui.esc(info['title'])}</div>"
                f"<div class='pdesc' style='min-height:3.2em'>{ui.esc(info['blurb'])}</div>",
                unsafe_allow_html=True,
            )
            if st.button(f"Explore {info['title'].split(' ')[0]}", key=f"explore_{cat}", width="stretch"):
                st.switch_page(ui.PAGES[cat.lower()])

    ui.ajrak()
    ui.section_title("Fresh picks", "A mix from across our collections.")
    picks = [prods[i] for i in (3, 9, 21, 17, 24, 15, 1, 22) if i < len(prods)]
    ui.product_grid(picks, "home", cols=4)

    ui.ajrak()
    ui.section_title("One country, many traditions", "Every region has its own way of dressing up.")
    regions = [
        ("Punjab", "Nagra khussa, tillay wali kheri and festive waistcoats for weddings and Eid."),
        ("Khyber Pakhtunkhwa", "The Peshawari kaptaan chappal, the white pakol and the classic black waistcoat."),
        ("Balochistan", "Bold woven shawls, embroidered waistcoats and the long black pagri."),
        ("Sindh", "Ajrak in red and blue, mirror-work waistcoats and the proud Sindhi topi."),
        ("Gilgit-Baltistan", "Feathered Hunza caps, made for the valleys and the festivals."),
        ("Kashmir", "Kaani shawls, caps and waistcoats, the phiran and the straw pulhoer."),
    ]
    for row in (regions[:3], regions[3:]):
        cs = st.columns(3, gap="medium")
        for c, (r, t) in zip(cs, row):
            c.markdown(f"<div class='region-card'><h4>{r}</h4><p>{t}</p></div>", unsafe_allow_html=True)
        st.write("")

    ui.ajrak()
    c1, c2, c3 = st.columns(3, gap="medium")
    c1.markdown(
        "<div class='promo-card' style='background:linear-gradient(135deg,#0E6B3A,#063D21)'><h4>Pay on delivery</h4>"
        "<p>No advance payment. We confirm your order by phone and you pay the rider when it arrives.</p></div>",
        unsafe_allow_html=True,
    )
    c2.markdown(
        "<div class='promo-card' style='background:linear-gradient(135deg,#A01C1C,#5E0F14)'><h4>Made your way</h4>"
        f"<p>Add your name in embroidery, ask for your own size or colour. Customization takes {config.CUSTOMIZATION_DAYS}.</p></div>",
        unsafe_allow_html=True,
    )
    c3.markdown(
        "<div class='promo-card' style='background:linear-gradient(135deg,#2A2F6B,#15183D)'><h4>Fair prices</h4>"
        f"<p>Original and sale price side by side, and free delivery on orders above {ui.rs(config.FREE_DELIVERY_ABOVE)}.</p></div>",
        unsafe_allow_html=True,
    )
    ui.footer()


# ----------------------------------------------------------------------------
# Category pages
# ----------------------------------------------------------------------------
def shop_page(cat):
    if st.session_state.get("view_pid"):
        return product_detail(st.session_state["view_pid"])
    ui.top_strip()
    ui.category_banner(cat)
    prods = [p for p in D.load_products() if p["category"] == cat]

    f1, f2, f3, f4 = st.columns([1.6, 1.2, 1.2, 1.4])
    q = f1.text_input("Search", placeholder="Search in " + D.CATEGORY_INFO[cat]["title"], key=f"q_{cat}")
    regions = ["All regions"] + sorted({p["region"] for p in prods})
    region = f2.selectbox("Region", regions, key=f"rg_{cat}")
    sort = f3.selectbox("Sort by", ["Featured", "Price: low to high", "Price: high to low", "Biggest discount"], key=f"so_{cat}")
    lo, hi = min(p["sale"] for p in prods), max(p["sale"] for p in prods)
    maxp = f4.slider("Max price (Rs)", lo, hi, hi, step=100, key=f"mp_{cat}") if lo < hi else hi

    shown = [
        p for p in prods
        if p["sale"] <= maxp
        and (region == "All regions" or p["region"] == region)
        and (not q.strip() or q.strip().lower() in (p["name"] + " " + p["short"] + " " + p["region"]).lower())
    ]
    if sort == "Price: low to high":
        shown.sort(key=lambda p: p["sale"])
    elif sort == "Price: high to low":
        shown.sort(key=lambda p: -p["sale"])
    elif sort == "Biggest discount":
        shown.sort(key=lambda p: -p["discount"])

    st.caption(f"{len(shown)} product{'s' if len(shown) != 1 else ''}")
    if not shown:
        st.info("Nothing matches these filters. Try a different region or a higher price.")
    ui.product_grid(shown, "cat", cols=3)
    ui.footer()


def shoes():
    shop_page("Shoes")


def caps():
    shop_page("Caps")


def waistcoats():
    shop_page("Waistcoats")


def shawls():
    shop_page("Shawls")


# ----------------------------------------------------------------------------
# Cart and checkout
# ----------------------------------------------------------------------------
def _cart_step():
    items = ui.cart()
    ui.section_title("Your cart")
    for idx, it in enumerate(list(items)):
        p = D.product_by_id(it["pid"])
        with st.container(key=f"panel_ci_{idx}"):
            c1, c2, c3 = st.columns([1, 3, 1.4], gap="medium")
            data = D.img_bytes(p["thumb"])
            if data:
                c1.image(data, width="stretch")
            c2.markdown(f"**{ui.esc(p['name'])}**")
            c2.caption(f"Size: {it['size']}  |  Colour: {it['color']}  |  {ui.rs(p['sale'])} each")
            if it.get("custom"):
                c2.caption("Customization: " + ui.custom_text(it["custom"]) + f"  (+{ui.rs(config.CUSTOMIZATION_FEE)} each)")
            q = c3.number_input("Qty", 1, config.MAX_QTY_PER_ITEM, it["qty"], key=f"cq_{idx}_{it['pid']}")
            if q != it["qty"]:
                it["qty"] = int(q)
                st.rerun()
            c3.markdown(f"**{ui.rs(ui.line_total(it))}**")
            if c3.button("Remove", key=f"rm_{idx}_{it['pid']}"):
                items.pop(idx)
                st.rerun()
    sub = ui.cart_subtotal()
    dl = ui.delivery_for(sub)
    st.markdown(
        f"<div class='sum'>Subtotal: <b>{ui.rs(sub)}</b><br>Delivery: <b>{'Free' if dl == 0 else ui.rs(dl)}</b><br>"
        f"Total to pay on delivery: <b>{ui.rs(sub + dl)}</b></div>",
        unsafe_allow_html=True,
    )
    if dl:
        need = config.FREE_DELIVERY_ABOVE - sub
        st.caption(f"Add {ui.rs(need)} more to get free delivery.")
        st.progress(min(1.0, sub / config.FREE_DELIVERY_ABOVE))
    b1, b2 = st.columns(2)
    if b1.button("Continue shopping", width="stretch"):
        st.switch_page(ui.PAGES["home"])
    if b2.button("Proceed to checkout", type="primary", width="stretch"):
        st.session_state["cart_step"] = "details"
        st.rerun()


def _info_tabs():
    t1, t2, t3, t4 = st.tabs(["Payment terms", "Shipping and delivery", "Returns and exchange", "Customization"])
    with t1:
        st.markdown(
            "- Payment method: **Cash on Delivery (COD)** only for now. Online payment will be added later.\n"
            "- You pay the full amount in cash to the delivery rider when the parcel arrives.\n"
            "- Please keep the exact amount ready. The total includes delivery and any customization charges.\n"
            "- We confirm every order by phone before dispatch. Orders we cannot confirm may be cancelled."
        )
    with t2:
        st.markdown(
            f"- Delivery time: **{config.DELIVERY_DAYS_CITY}** in main cities, **{config.DELIVERY_DAYS_OTHER}** in other cities and towns.\n"
            f"- Delivery charge: {ui.rs(config.DELIVERY_CHARGE)}, **free** on orders of {ui.rs(config.FREE_DELIVERY_ABOVE)} or more.\n"
            "- Customised items take extra time (see the Customization tab) before dispatch.\n"
            "- Please give a complete address and a mobile number that is reachable on the delivery day."
        )
    with t3:
        st.markdown(
            f"- Exchange within **{config.RETURN_DAYS} days** of delivery for a wrong size or a fault.\n"
            "- Items must be unused, unwashed and in the original condition.\n"
            "- Customised and embroidered items cannot be returned or exchanged."
        )
    with t4:
        st.markdown(
            f"- Customization (embroidery, custom size, colour request) costs {ui.rs(config.CUSTOMIZATION_FEE)} per item.\n"
            f"- Customised orders are ready in **{config.CUSTOMIZATION_DAYS}**, then shipped.\n"
            "- We will contact you to confirm the details (spelling of names, measurements) before we start."
        )


def _details_step():
    user = st.session_state.get("user") or {}
    ui.section_title("Delivery details")
    sub = ui.cart_subtotal()
    dl = ui.delivery_for(sub)
    total = sub + dl
    st.markdown(
        "<div class='sum'>" + "<br>".join(ui.esc(ui.item_label(i)) + (" (customised)" if i.get("custom") else "") for i in ui.cart())
        + f"<br><br>Subtotal <b>{ui.rs(sub)}</b> | Delivery <b>{'Free' if dl == 0 else ui.rs(dl)}</b> | "
        f"To pay on delivery <b>{ui.rs(total)}</b></div>",
        unsafe_allow_html=True,
    )
    st.write("")
    c1, c2 = st.columns(2)
    name = c1.text_input("Full name", value=user.get("name", "") if not user.get("guest") else "", key="co_name")
    phone = c2.text_input("Mobile number", value=user.get("phone", ""), placeholder="03XX XXXXXXX", key="co_phone")
    c3, c4 = st.columns(2)
    city = c3.text_input("City", value=user.get("city", ""), key="co_city")
    email = c4.text_input("Email (optional)", value=user.get("email", ""), key="co_email", disabled=bool(user.get("email")))
    address = st.text_area("Complete delivery address", value=user.get("address", ""), height=90, key="co_addr")
    notes = st.text_input("Note for us (optional)", key="co_notes")
    st.radio("Payment method", ["Cash on Delivery (pay the rider when your parcel arrives)"], key="co_pay")
    st.caption("Online payment (JazzCash, Easypaisa, card) is not available yet.")
    ui.section_title("Before you order")
    _info_tabs()
    agree = st.checkbox("I have read and agree to the payment, delivery and return terms above", key="co_agree")

    b1, b2 = st.columns(2)
    if b1.button("Back to cart", width="stretch"):
        st.session_state["cart_step"] = "cart"
        st.rerun()
    if b2.button("Place order (Cash on Delivery)", type="primary", width="stretch"):
        ph = B.normalise_phone(phone)
        if len(name.strip()) < 3:
            st.error("Please enter your full name.")
        elif not ph:
            st.error("Enter a valid Pakistani mobile number, for example 03001234567.")
        elif len(city.strip()) < 2:
            st.error("Please enter your city.")
        elif len(address.strip()) < 10:
            st.error("Please enter your complete address so the rider can find you.")
        elif email.strip() and not B.valid_email(email):
            st.error("The email address does not look right.")
        elif not agree:
            st.error("Please tick the box to confirm you agree to the terms.")
        elif st.session_state.get("orders_sent", 0) >= 5:
            st.error("Too many orders from this device. Please contact us on WhatsApp.")
        else:
            oid = B.new_order_id()
            order = {
                "order_id": oid, "name": name.strip(), "phone": ph, "city": city.strip(), "address": address.strip(),
                "items": " | ".join(ui.item_label(i) for i in ui.cart()), "total": total, "payment": "COD",
                "customization": " | ".join(
                    f"{D.product_by_id(i['pid'])['name']}: {ui.custom_text(i['custom'])}" for i in ui.cart() if i.get("custom")
                ),
                "notes": notes.strip(), "email": (user.get("email") or email).strip().lower(),
            }
            with st.spinner("Placing your order..."):
                res = B.place_order(order)
            if res.get("ok"):
                st.session_state["orders_sent"] = st.session_state.get("orders_sent", 0) + 1
                st.session_state["last_order"] = {**order, "delivery": dl, "subtotal": sub}
                st.session_state["cart"] = []
                st.session_state["cart_step"] = "done"
                st.rerun()
            else:
                st.error("We could not save your order. Please try again, or order on WhatsApp.")
    if ui.whatsapp_ready():
        msg = "Assalam o Alaikum, I want to order: " + " | ".join(ui.item_label(i) for i in ui.cart())
        st.link_button("Order on WhatsApp instead", ui.whatsapp_link(msg), width="stretch")


def _done_step():
    o = st.session_state.get("last_order")
    if not o:
        st.session_state["cart_step"] = "cart"
        st.rerun()
    st.success("Shukriya! Your order has been placed.")
    ui.section_title(f"Order {o['order_id']}")
    st.markdown(
        f"<div class='sum'>{ui.esc(o['items']).replace(' | ', '<br>')}<br><br>"
        f"Total to pay on delivery: <b>{ui.rs(o['total'])}</b><br>"
        f"Deliver to: {ui.esc(o['name'])}, {ui.esc(o['address'])}, {ui.esc(o['city'])}<br>Phone: {ui.esc(o['phone'])}</div>",
        unsafe_allow_html=True,
    )
    st.markdown("#### What happens next")
    st.markdown(
        "1. We call you on the number above to confirm the order (and customization details, if any).\n"
        f"2. Your parcel is dispatched. Delivery takes {config.DELIVERY_DAYS_CITY} in main cities, "
        f"{config.DELIVERY_DAYS_OTHER} elsewhere. Customised items need {config.CUSTOMIZATION_DAYS} first.\n"
        "3. Keep the cash ready and pay the rider when your parcel arrives."
    )
    b1, b2 = st.columns(2)
    if b1.button("Continue shopping", type="primary", width="stretch"):
        st.session_state["cart_step"] = "cart"
        st.switch_page(ui.PAGES["home"])
    if not (st.session_state.get("user") or {}).get("guest") and b2.button("View my orders", width="stretch"):
        st.session_state["cart_step"] = "cart"
        st.switch_page(ui.PAGES["profile"])


def cart_page():
    ui.top_strip()
    step = st.session_state.get("cart_step", "cart")
    if step == "done":
        _done_step()
    elif not ui.cart():
        ui.section_title("Your cart")
        st.info("Your cart is empty.")
        if st.button("Start shopping", type="primary"):
            st.switch_page(ui.PAGES["home"])
    elif step == "details":
        _details_step()
    else:
        _cart_step()
    ui.footer()


# ----------------------------------------------------------------------------
# About
# ----------------------------------------------------------------------------
def about():
    ui.top_strip()
    st.markdown("# About MardAan")
    st.markdown("<p class='sec-sub'>From the Karakoram to the Indus.</p>", unsafe_allow_html=True)
    c1, c2 = st.columns([1.1, 1], gap="large")
    with c1:
        data = D.img_bytes("logo_full.jpg")
        if data:
            st.image(data, width="stretch")
    with c2:
        st.markdown(
            "**MardAan** (Man Pride) is a home for Pakistani men who want to wear their culture without searching "
            "ten different markets for it. From the curled toe of a Punjabi khussa to a feathered cap from the "
            "northern valleys, a Sindhi ajrak or a Kashmiri kaani shawl, we bring regional heritage menswear "
            "together in one place, at fair prices, with real discounts."
        )
        st.markdown(
            "Our promise is simple: clear photos, honest descriptions, cash on delivery, and the option to have "
            "your piece made your way."
        )
        st.markdown(f"<p class='urdu' style='color:var(--crimson)!important'>{ui.esc(config.URDU_SLOGAN)}</p>", unsafe_allow_html=True)
    ui.ajrak()
    t1, t2, t3, t4 = st.tabs(["Our values", "Delivery and payment", "Returns and customization", "Contact"])
    with t1:
        v1, v2, v3 = st.columns(3, gap="medium")
        v1.markdown("<div class='region-card'><h4>Rooted in culture</h4><p>Every product comes from a real regional tradition across Pakistan.</p></div>", unsafe_allow_html=True)
        v2.markdown("<div class='region-card'><h4>Fair and clear</h4><p>Original price, sale price and a plain description, no surprises.</p></div>", unsafe_allow_html=True)
        v3.markdown("<div class='region-card'><h4>Made your way</h4><p>Embroidery, custom sizes and colour requests on most pieces.</p></div>", unsafe_allow_html=True)
    with t2:
        _info_tabs()
    with t3:
        st.markdown(
            f"**Returns:** exchange within {config.RETURN_DAYS} days of delivery for a wrong size or a fault, if the item is unused. "
            "Customised items cannot be returned.\n\n"
            f"**Customization:** {ui.rs(config.CUSTOMIZATION_FEE)} per item, ready in {config.CUSTOMIZATION_DAYS}. "
            "Use the Customize section on any product page."
        )
    with t4:
        if ui.whatsapp_ready():
            st.markdown(f"WhatsApp: +{config.WHATSAPP_NUMBER}")
            st.link_button("Chat on WhatsApp", ui.whatsapp_link("Assalam o Alaikum, I have a question about MardAan."))
        else:
            st.markdown("Contact details will be added here soon.")
        if config.CONTACT_EMAIL:
            st.markdown(f"Email: {config.CONTACT_EMAIL}")
    ui.footer()


# ----------------------------------------------------------------------------
# Profile
# ----------------------------------------------------------------------------
def _process_photo(file):
    im = Image.open(file).convert("RGB")
    s = min(im.size)
    l, t = (im.width - s) // 2, (im.height - s) // 2
    im = im.crop((l, t, l + s, t + s)).resize((160, 160), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=72, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def profile():
    ui.top_strip()
    user = st.session_state.get("user") or {}
    st.markdown("# My profile")
    if user.get("guest"):
        st.info("You are browsing as a guest. Create a free account to save your details, set a profile picture and see your orders.")
        if st.button("Log in or create account", type="primary"):
            for k in ("user", "pw_hash", "last_order"):
                st.session_state.pop(k, None)
            st.rerun()
        ui.footer()
        return

    ph = st.session_state.get("pw_hash", "")
    c1, c2 = st.columns([1, 2.4], gap="large")
    with c1:
        if user.get("photo"):
            st.markdown(f"<img class='avatar' src='{user['photo']}'>", unsafe_allow_html=True)
        else:
            initial = (user.get("name") or "?")[:1].upper()
            st.markdown(f"<div class='avatar-ph'>{ui.esc(initial)}</div>", unsafe_allow_html=True)
        st.markdown(f"**{ui.esc(user.get('name', ''))}**")
        st.caption(user.get("email", ""))
        up = st.file_uploader("Change profile picture", type=["png", "jpg", "jpeg"], key="dp_up")
    with c2:
        with st.container(key="panel_prof"):
            name = st.text_input("Full name", value=user.get("name", ""), key="pf_name")
            phone = st.text_input("Mobile number", value=user.get("phone", ""), placeholder="03XX XXXXXXX", key="pf_phone")
            city = st.text_input("City", value=user.get("city", ""), key="pf_city")
            address = st.text_area("Delivery address", value=user.get("address", ""), height=90, key="pf_addr")
            if st.button("Save changes", type="primary", key="pf_save"):
                phn = B.normalise_phone(phone) if phone.strip() else ""
                if len(name.strip()) < 3:
                    st.error("Please enter your full name.")
                elif phone.strip() and not phn:
                    st.error("Mobile number looks wrong. Use a format like 03001234567.")
                else:
                    photo = None
                    if up is not None:
                        try:
                            photo = _process_photo(up)
                        except Exception:
                            st.error("That picture could not be read. Try a different JPG or PNG.")
                            st.stop()
                    res = B.update_profile(user, ph, name.strip(), phn, city.strip(), address.strip(), photo)
                    if res.get("ok"):
                        user.update(name=name.strip(), phone=phn, city=city.strip(), address=address.strip())
                        if photo is not None:
                            user["photo"] = photo
                        st.session_state["user"] = user
                        st.success("Profile saved.")
                        st.rerun()
                    else:
                        st.error("We could not save your profile right now. Please try again.")

    ui.ajrak()
    st.markdown("### My orders")
    res = B.my_orders(user["email"], ph)
    orders = res.get("orders", []) if res.get("ok") else []
    if not res.get("ok"):
        st.caption("Orders could not be loaded right now.")
    elif not orders:
        st.caption("No orders yet. When you place one, it will show up here.")
    for o in orders:
        label = f"{o.get('order_id', '')}  |  {o.get('time', '')}  |  Rs {int(float(o.get('total', 0))):,}  |  {o.get('status', 'New')}"
        with st.expander(label):
            st.write(str(o.get("items", "")).replace(" | ", "\n\n"))
    ui.footer()


# ----------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------
def _set_theme():
    st.session_state["theme"] = "dark" if st.session_state.get("theme_choice") == "Dark" else "light"


def settings():
    ui.top_strip()
    user = st.session_state.get("user") or {}
    st.markdown("# Settings")
    with st.container(key="panel_set1"):
        st.markdown("### Appearance")
        st.radio(
            "Theme",
            ["Light", "Dark"],
            index=1 if st.session_state.get("theme") == "dark" else 0,
            horizontal=True,
            key="theme_choice",
            on_change=_set_theme,
        )
        st.caption("Dark mode is easier on the eyes at night.")
    st.write("")
    if not user.get("guest"):
        with st.container(key="panel_set2"):
            st.markdown("### Password")
            old = st.text_input("Current password", type="password", key="pw_old")
            new = st.text_input("New password (at least 6 characters)", type="password", key="pw_new")
            new2 = st.text_input("Confirm new password", type="password", key="pw_new2")
            if st.button("Change password", key="pw_btn"):
                if not old or len(new) < 6:
                    st.error("Enter your current password and a new one of at least 6 characters.")
                elif new != new2:
                    st.error("The new passwords do not match.")
                else:
                    res = B.change_password(user["email"], old, new)
                    if res.get("ok"):
                        st.session_state["pw_hash"] = res["hash"]
                        st.success("Password changed.")
                    elif res.get("error") == "bad":
                        st.error("Your current password is not correct.")
                    else:
                        st.error("We could not change the password right now. Please try again.")
        st.write("")
    with st.container(key="panel_set3"):
        st.markdown("### Session")
        c1, c2 = st.columns(2)
        if c1.button("Clear my cart", width="stretch"):
            st.session_state["cart"] = []
            st.session_state["cart_step"] = "cart"
            st.toast("Cart cleared")
        if c2.button("Log out", type="primary", width="stretch"):
            for k in list(st.session_state.keys()):
                if k not in ("theme",):
                    del st.session_state[k]
            st.rerun()
        if B.demo_mode():
            st.caption("Demo mode: accounts and orders are temporary until the shop's Google Sheet is connected.")
    ui.footer()
