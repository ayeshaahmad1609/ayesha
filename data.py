import base64
import csv
import io
from functools import lru_cache
from pathlib import Path

from PIL import Image

try:
    from images_data import IMAGES
except ImportError:  # the site still runs, just without pictures
    IMAGES = {}

BASE = Path(__file__).parent

CATEGORIES = ["Shoes", "Caps", "Waistcoats", "Shawls"]

CATEGORY_INFO = {
    "Shoes": {
        "title": "Shoes",
        "slogan": "Walk the way your elders walked, with a little more swagger.",
        "sub": "Kaptaan chappals, khussas, kheri and Kashmiri pulhoer",
        "blurb": "Footwear that carries a region in every stitch.",
        "color": "#A01C1C",
        "color2": "#5E0F14",
        "emoji": "👞",
    },
    "Caps": {
        "title": "Caps & Turbans",
        "slogan": "Every cap carries the story of a valley.",
        "sub": "Pakol, Hunza, Sindhi topi, Kashmiri kaani and Balochi pagri",
        "blurb": "Crown your outfit the traditional way.",
        "color": "#0E6B3A",
        "color2": "#063D21",
        "emoji": "🧢",
    },
    "Waistcoats": {
        "title": "Waistcoats & Jackets",
        "slogan": "Stitched in tradition. Worn with pride.",
        "sub": "Sindhi, Balochi, Pashtun, Punjabi and Kashmiri waistcoats, Nehru jackets and phiran",
        "blurb": "The one layer that turns any kameez into an occasion.",
        "color": "#2A2F6B",
        "color2": "#15183D",
        "emoji": "🧥",
    },
    "Shawls": {
        "title": "Shawls & Chadars",
        "slogan": "Woven in the mountains. Wrapped around your shoulders.",
        "sub": "Ajrak, Balochi, Swati, Kashmiri kaani, Baghdadi chadar and more",
        "blurb": "Warmth, colour and craft, all in one drape.",
        "color": "#B8791F",
        "color2": "#6B3F0C",
        "emoji": "🧣",
    },
}

REGIONS = ["Punjab", "KPK", "Balochistan", "Sindh", "Gilgit-Baltistan", "Kashmir", "Pakistan"]

# What a customer can customise, by category
CUSTOM_OPTIONS = {
    "Shoes": [
        ("Custom size (send foot length in cm)", "text"),
        ("Different colour request", "text"),
        ("Name or initials embroidery on the heel", "text"),
    ],
    "Caps": [
        ("Custom head size (circumference in cm)", "text"),
        ("Name or initials embroidery", "text"),
        ("Add feather or brooch (describe)", "text"),
    ],
    "Waistcoats": [
        ("Custom measurements (chest and length in inches)", "text"),
        ("Button style or colour", "text"),
        ("Name or initials embroidery on the pocket", "text"),
    ],
    "Shawls": [
        ("Name or monogram embroidery on the corner", "text"),
        ("Colour request", "text"),
    ],
}


def img_bytes(name):
    data = IMAGES.get(name)
    return base64.b64decode(data) if data else None


def img_uri(name):
    data = IMAGES.get(name)
    if not data:
        return ""
    mime = "image/png" if name.endswith(".png") else "image/jpeg"
    return f"data:{mime};base64,{data}"


@lru_cache(maxsize=None)
def pil_image(name):
    raw = img_bytes(name)
    return Image.open(io.BytesIO(raw)) if raw else None


@lru_cache(maxsize=1)
def load_products():
    items = []
    with open(BASE / "products.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if not (r.get("name") or "").strip():
                continue
            price = int(r["price"])
            sale = int(r["sale_price"]) if (r.get("sale_price") or "").strip() else price
            items.append(
                {
                    "id": r["id"].strip(),
                    "name": r["name"].strip(),
                    "category": r["category"].strip(),
                    "region": r["region"].strip(),
                    "price": price,
                    "sale": sale,
                    "discount": round(100 * (price - sale) / price) if sale < price else 0,
                    "sizes": [s.strip() for s in r["sizes"].split("|") if s.strip()],
                    "colors": [c.strip() for c in r["colors"].split("|") if c.strip()],
                    "short": r["short_desc"].strip(),
                    "long": r["description"].strip(),
                    "images": [i.strip() for i in r["images"].split("|") if i.strip()],
                    "thumb": f"t_{r['id'].strip()}.jpg",
                    "customizable": r["customizable"].strip().lower() in ("yes", "y", "true", "1"),
                    "in_stock": r["in_stock"].strip().lower() in ("yes", "y", "true", "1"),
                }
            )
    return items


def product_by_id(pid):
    for p in load_products():
        if p["id"] == pid:
            return p
    return None
