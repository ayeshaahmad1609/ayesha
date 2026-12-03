"""Accounts, profile and orders.

Uses a Google Sheet through an Apps Script web app when SHEET_WEBHOOK_URL is set in
Streamlit secrets. Without it, the site runs in demo mode: accounts and orders are kept
in memory only and disappear when the app restarts.
"""
import hashlib
import json
import random
import re
from datetime import datetime

import requests
import streamlit as st

DEFAULT_SALT = "mardaan-v1"


def webhook():
    try:
        return st.secrets.get("SHEET_WEBHOOK_URL", "")
    except Exception:
        return ""


def app_salt():
    try:
        return st.secrets.get("APP_SALT", DEFAULT_SALT)
    except Exception:
        return DEFAULT_SALT


def demo_mode():
    return not webhook()


def hash_password(email, password):
    salt = (email.strip().lower() + "|" + app_salt()).encode()
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120_000).hex()


def valid_email(email):
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", (email or "").strip()))


def normalise_phone(raw):
    d = re.sub(r"[^\d+]", "", raw or "")
    if d.startswith("+92"):
        d = "0" + d[3:]
    elif d.startswith("92") and len(d) == 12:
        d = "0" + d[2:]
    return d if re.fullmatch(r"03\d{9}", d) else None


def clean(text):
    """Stop spreadsheet formulas from being injected through form text."""
    t = (text or "").strip()
    return "'" + t if t[:1] in ("=", "+", "-", "@") else t


# ---------------------------------------------------------------- demo store
@st.cache_resource
def _demo_db():
    return {"users": {}, "orders": []}


# ---------------------------------------------------------------- remote call
def _call(payload):
    url = webhook()
    try:
        r = requests.post(
            url,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            timeout=30,
        )
        return r.json()
    except (requests.RequestException, ValueError):
        return {"ok": False, "error": "network"}


# ---------------------------------------------------------------- accounts
def register(name, email, phone, password):
    email = email.strip().lower()
    ph = hash_password(email, password)
    if demo_mode():
        db = _demo_db()
        if email in db["users"]:
            return {"ok": False, "error": "exists"}
        user = {"email": email, "name": name.strip(), "phone": phone, "city": "", "address": "", "photo": ""}
        db["users"][email] = {"hash": ph, **user}
        return {"ok": True, "user": user, "hash": ph}
    res = _call({"action": "register", "email": email, "name": clean(name), "phone": "'" + phone if phone else "", "passhash": ph})
    if res.get("ok"):
        res["hash"] = ph
    return res


def login(email, password):
    email = email.strip().lower()
    ph = hash_password(email, password)
    if demo_mode():
        u = _demo_db()["users"].get(email)
        if not u or u["hash"] != ph:
            return {"ok": False, "error": "bad"}
        return {"ok": True, "user": {k: v for k, v in u.items() if k != "hash"}, "hash": ph}
    res = _call({"action": "login", "email": email, "passhash": ph})
    if res.get("ok"):
        res["hash"] = ph
    return res


def update_profile(user, ph, name, phone, city, address, photo=None):
    email = user["email"]
    photo_val = user.get("photo", "") if photo is None else photo
    if demo_mode():
        u = _demo_db()["users"].get(email)
        if not u or u["hash"] != ph:
            return {"ok": False, "error": "bad"}
        u.update(name=name, phone=phone, city=city, address=address, photo=photo_val)
        return {"ok": True}
    return _call(
        {
            "action": "update_profile", "email": email, "passhash": ph,
            "name": clean(name), "phone": "'" + phone if phone else "", "city": clean(city),
            "address": clean(address), "photo": photo_val,
        }
    )


def change_password(email, old_password, new_password):
    old_h, new_h = hash_password(email, old_password), hash_password(email, new_password)
    if demo_mode():
        u = _demo_db()["users"].get(email.lower())
        if not u or u["hash"] != old_h:
            return {"ok": False, "error": "bad"}
        u["hash"] = new_h
        return {"ok": True, "hash": new_h}
    res = _call({"action": "change_password", "email": email, "passhash": old_h, "newhash": new_h})
    if res.get("ok"):
        res["hash"] = new_h
    return res


# ---------------------------------------------------------------- orders
def new_order_id():
    return "MA" + datetime.now().strftime("%y%m%d") + "-" + str(random.randint(1000, 9999))


def place_order(order):
    """order: dict with order_id, name, phone, city, address, items, total, payment, customization, notes, email."""
    payload = {"action": "order", **{k: (clean(v) if isinstance(v, str) else v) for k, v in order.items()}}
    payload["phone"] = "'" + order["phone"]
    if demo_mode():
        _demo_db()["orders"].append({**order, "time": datetime.now().strftime("%Y-%m-%d %H:%M"), "status": "New"})
        return {"ok": True}
    return _call(payload)


def my_orders(email, ph):
    if demo_mode():
        rows = [o for o in _demo_db()["orders"] if (o.get("email") or "").lower() == email.lower()]
        return {"ok": True, "orders": list(reversed(rows))[:20]}
    res = _call({"action": "my_orders", "email": email, "passhash": ph})
    return res
