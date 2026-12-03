import html
import urllib.parse

import streamlit as st
import streamlit.components.v1 as components

import config
import data as D

PAGES = {}  # filled in by app.py on every run


def esc(s):
    return html.escape(str(s))


def rs(n):
    return f"Rs {int(n):,}"


# ----------------------------------------------------------------------------
# Theme
# ----------------------------------------------------------------------------
LIGHT = dict(
    bg="#FDF4E3", surface="#FFFCF5", surface2="#F6E9CC", ink="#1F2A24", muted="#5C6558", head="#0A4A28",
    green="#0E6B3A", green_deep="#0A4A28", crimson="#A01C1C", gold="#C0902E", line="#E7D5AE",
)
DARK = dict(
    bg="#0F1913", surface="#17251C", surface2="#213428", ink="#F3EAD6", muted="#B9C2AC", head="#F0D9A0",
    green="#1E8F57", green_deep="#126B3F", crimson="#E5675F", gold="#E3B552", line="#2E4535",
)

AJRAK_SVG = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='32' height='14'%3E"
    "%3Crect width='32' height='14' fill='%230E6B3A'/%3E"
    "%3Cpolygon points='16,1 25,7 16,13 7,7' fill='%23C0902E'/%3E"
    "%3Cpolygon points='16,4 21,7 16,10 11,7' fill='%23A01C1C'/%3E%3C/svg%3E"
)

STATIC_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;700;900&family=Hanken+Grotesk:wght@400;500;600;700&family=Noto+Nastaliq+Urdu:wght@500;700&display=swap');

html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background: var(--bg) !important; color: var(--ink); font-family: 'Hanken Grotesk', system-ui, sans-serif;
  color-scheme: var(--scheme);
}
[data-testid="stHeader"] { background: #FDF4E3 !important; border-bottom: 3px solid var(--gold); }
[data-testid="stHeader"] a, [data-testid="stHeader"] button, [data-testid="stHeader"] p, [data-testid="stHeader"] span { color: #0A4A28 !important; font-weight: 600; }
[data-testid="stLogo"], .stLogo { height: 3.1rem !important; width: auto !important; max-width: none !important; }
.block-container { max-width: 1200px; padding-top: 1.2rem; padding-bottom: 3rem; }
footer { visibility: hidden; }
#MainMenu { visibility: hidden; }

h1, h2, h3, h4 { font-family: 'Playfair Display', Georgia, serif !important; color: var(--head) !important; font-weight: 700 !important; letter-spacing: .2px; }
.stMarkdown p, .stMarkdown li, label, [data-testid="stWidgetLabel"] p, [data-testid="stRadio"] p, [data-testid="stCheckbox"] p, [data-testid="stToggle"] p { color: var(--ink); }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--muted) !important; }

.stTextInput input, .stTextArea textarea, .stNumberInput input {
  background: var(--surface) !important; color: var(--ink) !important; border: 1px solid var(--line) !important; border-radius: 8px;
}
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"] { background: var(--surface) !important; border-color: var(--line) !important; }
[data-baseweb="select"] div, [data-baseweb="select"] span, [data-baseweb="select"] input { color: var(--ink) !important; }
[data-baseweb="popover"] ul, [data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] { background: var(--surface) !important; }
[data-baseweb="popover"] li, [data-baseweb="popover"] li * { color: var(--ink) !important; }
.stNumberInput button { background: var(--surface2) !important; color: var(--ink) !important; }
button[data-baseweb="tab"] p { color: var(--ink); font-weight: 600; }
[data-baseweb="tab-highlight"] { background: var(--crimson) !important; }
[data-testid="stExpander"] { background: var(--surface); border: 1px solid var(--line); border-radius: 10px; }
[data-testid="stExpander"] summary p, [data-testid="stExpander"] summary span { color: var(--ink) !important; font-weight: 600; }
[data-testid="stFileUploader"] section { background: var(--surface); border: 1px dashed var(--gold); }
[data-testid="stFileUploader"] small, [data-testid="stFileUploader"] span, [data-testid="stFileUploader"] p { color: var(--muted) !important; }

[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"], .stLinkButton a {
  border-radius: 10px; border: 1.5px solid var(--gold) !important; background: var(--surface) !important; font-weight: 600;
}
[data-testid="stBaseButton-secondary"] p, [data-testid="stBaseButton-secondaryFormSubmit"] p, .stLinkButton a p { color: var(--head) !important; }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
  border-radius: 10px; border: none !important; background: linear-gradient(135deg, var(--green), var(--green-deep)) !important; font-weight: 600;
}
[data-testid="stBaseButton-primary"] p, [data-testid="stBaseButton-primaryFormSubmit"] p { color: #FFF8EC !important; }
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseButton-primary"]:hover { filter: brightness(1.08); }

[class*="st-key-card_"], [class*="st-key-tile_"], [class*="st-key-panel_"] {
  background: var(--surface); border: 1px solid var(--line); border-radius: 14px; padding: 12px;
  box-shadow: 0 2px 10px rgba(0,0,0,.06); transition: transform .15s ease, box-shadow .15s ease;
}
[class*="st-key-card_"]:hover, [class*="st-key-tile_"]:hover { transform: translateY(-3px); box-shadow: 0 8px 22px rgba(0,0,0,.14); }
[class*="st-key-panel_"] { padding: 22px; }
[class*="st-key-card_"] img, [class*="st-key-tile_"] img { border-radius: 10px; }

.strip { background: linear-gradient(90deg, var(--green_deep_c), var(--green_c)); color: #FFF8EC; text-align: center; padding: 9px 14px;
  border-radius: 10px; font-size: .93rem; margin-bottom: 16px; }
.strip b { color: #F3CF7A; }
.ajrak { height: 12px; background-image: url("__AJRAK__"); background-size: auto 12px; border-radius: 6px; margin: 22px 0; }
.ajrak.flat { margin: 0; border-radius: 0 0 14px 14px; position: absolute; left: 0; right: 0; bottom: 0; }

.hero { position: relative; border-radius: 16px; overflow: hidden; min-height: 300px; background-size: cover; background-position: center top; display: flex; align-items: flex-end; }
.hero::before { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, rgba(7,44,26,.93) 0%, rgba(7,44,26,.70) 42%, rgba(7,44,26,.08) 88%); }
.hero-in { position: relative; padding: 28px 32px 34px 32px; max-width: 660px; color: #FFF8EC; }
.hero h1 { color: #FFF8EC !important; font-size: clamp(1.7rem, 4vw, 2.9rem); line-height: 1.12; margin: 0 0 8px 0; }
.hero p { color: #F5E8CB !important; margin: 0 0 6px 0; font-size: 1.02rem; }
.hero.short { min-height: 210px; }
.urdu { font-family: 'Noto Nastaliq Urdu', 'Playfair Display', serif; direction: rtl; font-size: 1.35rem; line-height: 2.1; color: #F3CF7A !important; }
@media (max-width: 700px) { .hero::before { background: linear-gradient(180deg, rgba(7,44,26,.55), rgba(7,44,26,.92)); } .hero-in { padding: 20px; } }

.cbanner { position: relative; border-radius: 16px; padding: 28px 30px 34px 30px; color: #FFF8EC; overflow: hidden; margin-bottom: 16px; }
.cbanner h1 { color: #FFF8EC !important; margin: 0 0 4px 0; font-size: clamp(1.6rem, 3.4vw, 2.4rem); }
.cbanner p { color: #F8EBD0 !important; margin: 2px 0; }
.cbanner .slogan { font-family: 'Playfair Display', serif; font-style: italic; font-size: 1.15rem; color: #F3CF7A !important; }

.pname { font-family: 'Playfair Display', Georgia, serif; font-size: 1.13rem; font-weight: 700; color: var(--head); line-height: 1.25; margin-top: 8px; min-height: 2.8em; }
.chips { display: flex; gap: 6px; flex-wrap: wrap; margin: 4px 0; }
.chip { background: var(--surface2); color: var(--head); font-size: .78rem; font-weight: 600; padding: 2px 9px; border-radius: 99px; border: 1px solid var(--line); }
.chip.gold { background: var(--gold); color: #2B1E05; border-color: var(--gold); }
.price-row { display: flex; align-items: baseline; gap: 9px; flex-wrap: wrap; margin: 6px 0 4px 0; }
.sale { font-size: 1.3rem; font-weight: 700; color: var(--crimson); }
.old { text-decoration: line-through; color: var(--muted); font-size: .95rem; }
.badge { background: var(--crimson); color: #fff; font-size: .8rem; font-weight: 700; padding: 2px 9px; border-radius: 99px; }
.pdesc { color: var(--muted); font-size: .92rem; line-height: 1.4; min-height: 4.2em; }

.sec-title { margin: 26px 0 4px 0; }
.sec-sub { color: var(--muted); margin: 0 0 14px 0; }
.region-card { background: var(--surface); border: 1px solid var(--line); border-top: 4px solid var(--gold); border-radius: 12px; padding: 14px 16px; height: 100%; }
.region-card h4 { margin: 0 0 4px 0; font-size: 1.05rem; }
.region-card p { margin: 0; color: var(--muted); font-size: .9rem; line-height: 1.4; }
.promo-card { border-radius: 14px; padding: 18px 20px; color: #FFF8EC; height: 100%; }
.promo-card h4 { color: #F7DF9C !important; margin: 0 0 6px 0; }
.promo-card p { color: #FBF1DA !important; margin: 0; font-size: .95rem; line-height: 1.45; }
.sum { background: var(--surface2); border: 1px solid var(--line); border-radius: 10px; padding: 12px 16px; line-height: 1.8; }
.sum b { color: var(--head); }
.avatar { width: 112px; height: 112px; border-radius: 50%; object-fit: cover; border: 4px solid var(--gold); }
.avatar-ph { width: 112px; height: 112px; border-radius: 50%; background: var(--green); color: #FFF8EC; display: flex; align-items: center; justify-content: center; font-size: 2.6rem; font-family: 'Playfair Display', serif; border: 4px solid var(--gold); }
.foot { text-align: center; color: var(--muted); font-size: .9rem; padding: 14px 0 4px 0; }
.foot b { color: var(--head); }
.price-big { font-size: 1.9rem; font-weight: 700; color: var(--crimson); }
.note { background: var(--surface2); border-left: 4px solid var(--gold); border-radius: 6px; padding: 10px 14px; font-size: .92rem; color: var(--ink); }
</style>
"""


def init_state():
    st.session_state.setdefault("theme", "light")
    st.session_state.setdefault("cart", [])
    st.session_state.setdefault("cart_step", "cart")


def inject_css():
    t = DARK if st.session_state.get("theme") == "dark" else LIGHT
    scheme = "dark" if st.session_state.get("theme") == "dark" else "light"
    root = (
        "<style>:root{"
        f"--bg:{t['bg']};--surface:{t['surface']};--surface2:{t['surface2']};--ink:{t['ink']};--muted:{t['muted']};"
        f"--head:{t['head']};--green:{t['green']};--green-deep:{t['green_deep']};--crimson:{t['crimson']};"
        f"--gold:{t['gold']};--line:{t['line']};--scheme:{scheme};"
        f"--green_c:{t['green']};--green_deep_c:{t['green_deep']};"
        "}</style>"
    )
    st.markdown(root + STATIC_CSS.replace("__AJRAK__", AJRAK_SVG), unsafe_allow_html=True)


def html_frame(page, height):
    """Embed an HTML page. Uses st.iframe on new Streamlit, components.html on older versions."""
    if hasattr(st, "iframe"):
        st.iframe(page, height=height)
    else:
        components.html(page, height=height)


def scroll_top():
    html_frame(
        "<script>try{var m=window.parent.document.querySelector('[data-testid=\"stMain\"]');"
        "if(m){m.scrollTo({top:0});}window.parent.scrollTo(0,0);}catch(e){}</script>",
        1,
    )


# ----------------------------------------------------------------------------
# Small building blocks
# ----------------------------------------------------------------------------
def ajrak():
    st.markdown("<div class='ajrak'></div>", unsafe_allow_html=True)


def top_strip():
    user = st.session_state.get("user") or {}
    name = "" if user.get("guest") else (user.get("name") or "").split(" ")[0]
    hi = f"Salaam, {esc(name)} &nbsp;|&nbsp; " if name else ""
    st.markdown(
        f"<div class='strip'>{hi}Free delivery on orders above <b>{rs(config.FREE_DELIVERY_ABOVE)}</b>"
        f" &nbsp;|&nbsp; Cash on Delivery &nbsp;|&nbsp; Customization available</div>",
        unsafe_allow_html=True,
    )


def section_title(title, sub=""):
    st.markdown(f"<h2 class='sec-title'>{esc(title)}</h2>", unsafe_allow_html=True)
    if sub:
        st.markdown(f"<p class='sec-sub'>{esc(sub)}</p>", unsafe_allow_html=True)


def hero(title, line, urdu="", short=False):
    uri = D.img_uri("hero_banner.jpg")
    u = f"<p class='urdu'>{esc(urdu)}</p>" if urdu else ""
    st.markdown(
        f"<div class='hero{' short' if short else ''}' style=\"background-image:url('{uri}')\">"
        f"<div class='hero-in'><h1>{title}</h1><p>{esc(line)}</p>{u}</div></div>",
        unsafe_allow_html=True,
    )


def category_banner(cat):
    c = D.CATEGORY_INFO[cat]
    st.markdown(
        f"<div class='cbanner' style='background:linear-gradient(120deg,{c['color']},{c['color2']})'>"
        f"<h1>{esc(c['title'])}</h1><p class='slogan'>{esc(c['slogan'])}</p><p>{esc(c['sub'])}</p>"
        f"<div class='ajrak flat'></div></div>",
        unsafe_allow_html=True,
    )


def whatsapp_ready():
    return "X" not in config.WHATSAPP_NUMBER.upper()


def whatsapp_link(text):
    return f"https://wa.me/{config.WHATSAPP_NUMBER}?text={urllib.parse.quote(text)}"


# ----------------------------------------------------------------------------
# Products
# ----------------------------------------------------------------------------
def open_product(pid):
    st.session_state["view_pid"] = pid
    st.rerun()


def product_card(p, ctx):
    with st.container(key=f"card_{ctx}_{p['id']}"):
        data = D.img_bytes(p["thumb"])
        if data:
            st.image(data, width="stretch")
        chips = f"<span class='chip'>{esc(p['region'])}</span>"
        if p["customizable"]:
            chips += "<span class='chip gold'>Customizable</span>"
        old = f"<span class='old'>{rs(p['price'])}</span>" if p["discount"] else ""
        badge = f"<span class='badge'>{p['discount']}% off</span>" if p["discount"] else ""
        st.markdown(
            f"<div class='pname'>{esc(p['name'])}</div><div class='chips'>{chips}</div>"
            f"<div class='price-row'><span class='sale'>{rs(p['sale'])}</span>{old}{badge}</div>"
            f"<div class='pdesc'>{esc(p['short'])}</div>",
            unsafe_allow_html=True,
        )
        if st.button("View details", key=f"view_{ctx}_{p['id']}", width="stretch"):
            open_product(p["id"])


def product_grid(products, ctx, cols=3):
    for i in range(0, len(products), cols):
        row = st.columns(cols, gap="medium")
        for col, p in zip(row, products[i : i + cols]):
            with col:
                product_card(p, ctx)
        st.write("")


# ----------------------------------------------------------------------------
# Zoom viewer (zoom in / out, drag, thumbnails for different angles)
# ----------------------------------------------------------------------------
VIEWER = """
<style>
*{box-sizing:border-box;font-family:'Hanken Grotesk',system-ui,sans-serif}
body{margin:0;background:transparent}
#stage{position:relative;height:__SH__px;overflow:hidden;border-radius:14px;background:__BG__;border:1px solid __LINE__;touch-action:none;user-select:none;-webkit-user-select:none}
#main{width:100%;height:100%;object-fit:contain;transform-origin:center center;will-change:transform;display:block}
#ctrl{display:flex;align-items:center;gap:8px;margin:10px 0 8px 0}
.b{border:1.5px solid __GOLD__;background:__BTN__;color:__TXT__;border-radius:9px;padding:7px 13px;font-weight:700;font-size:15px;cursor:pointer}
.b:hover{filter:brightness(.95)}
#zs{flex:1;accent-color:__GOLD__}
#pct{min-width:48px;text-align:right;color:__TXT__;font-size:13px;font-weight:600}
#thumbs{display:flex;gap:8px;flex-wrap:wrap}
.th{width:62px;height:62px;object-fit:cover;border-radius:9px;border:2px solid transparent;cursor:pointer;opacity:.75}
.th.on{border-color:__GOLD__;opacity:1}
#hint{position:absolute;left:10px;bottom:8px;background:rgba(0,0,0,.55);color:#fff;font-size:12px;padding:3px 9px;border-radius:99px;pointer-events:none}
</style>
<div id="stage"><img id="main" draggable="false" alt="product"><div id="hint">Scroll or pinch to zoom, drag to move</div></div>
<div id="ctrl"><button class="b" id="zo">&minus;</button><input type="range" id="zs" min="100" max="400" value="100"><button class="b" id="zi">+</button><span id="pct">100%</span><button class="b" id="rs">Reset</button></div>
<div id="thumbs"></div>
<script>
var imgs=__IMGS__, cur=0, scale=1, tx=0, ty=0;
var main=document.getElementById('main'), stage=document.getElementById('stage'), zs=document.getElementById('zs'), pct=document.getElementById('pct');
function clampT(){var w=stage.clientWidth,h=stage.clientHeight;var mx=Math.max(0,(w*scale-w)/2),my=Math.max(0,(h*scale-h)/2);tx=Math.min(mx,Math.max(-mx,tx));ty=Math.min(my,Math.max(-my,ty));}
function apply(){clampT();main.style.transform='translate('+tx+'px,'+ty+'px) scale('+scale+')';zs.value=Math.round(scale*100);pct.textContent=Math.round(scale*100)+'%';stage.style.cursor=scale>1?'grab':'zoom-in';}
function zoomTo(s,px,py){s=Math.min(4,Math.max(1,s));tx=px-(px-tx)*s/scale;ty=py-(py-ty)*s/scale;scale=s;if(scale===1){tx=0;ty=0;}apply();}
function centerPt(e){var r=stage.getBoundingClientRect();return [e.clientX-r.left-r.width/2,e.clientY-r.top-r.height/2];}
function show(i){cur=i;main.src=imgs[i];scale=1;tx=0;ty=0;apply();var t=document.querySelectorAll('.th');for(var k=0;k<t.length;k++){t[k].className='th'+(k===i?' on':'');}}
var th=document.getElementById('thumbs');
if(imgs.length>1){for(var i=0;i<imgs.length;i++){(function(i){var im=document.createElement('img');im.src=imgs[i];im.className='th';im.onclick=function(){show(i);};th.appendChild(im);})(i);}}
document.getElementById('zi').onclick=function(){zoomTo(scale+0.5,0,0);};
document.getElementById('zo').onclick=function(){zoomTo(scale-0.5,0,0);};
document.getElementById('rs').onclick=function(){scale=1;tx=0;ty=0;apply();};
zs.oninput=function(){zoomTo(zs.value/100,0,0);};
stage.addEventListener('wheel',function(e){e.preventDefault();var p=centerPt(e);zoomTo(scale*(e.deltaY<0?1.15:0.87),p[0],p[1]);},{passive:false});
stage.addEventListener('dblclick',function(e){var p=centerPt(e);zoomTo(scale>1?1:2.5,p[0],p[1]);});
var pts={}, last=null, pinch=0;
stage.addEventListener('pointerdown',function(e){stage.setPointerCapture(e.pointerId);pts[e.pointerId]=e;last=[e.clientX,e.clientY];if(scale>1)stage.style.cursor='grabbing';});
stage.addEventListener('pointermove',function(e){
  if(!pts[e.pointerId])return; pts[e.pointerId]=e; var ids=Object.keys(pts);
  if(ids.length===2){var a=pts[ids[0]],b=pts[ids[1]];var d=Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY);if(pinch){var r=stage.getBoundingClientRect();zoomTo(scale*d/pinch,(a.clientX+b.clientX)/2-r.left-r.width/2,(a.clientY+b.clientY)/2-r.top-r.height/2);}pinch=d;return;}
  if(scale>1&&last){tx+=e.clientX-last[0];ty+=e.clientY-last[1];last=[e.clientX,e.clientY];apply();}
});
function up(e){delete pts[e.pointerId];pinch=0;last=null;apply();}
stage.addEventListener('pointerup',up);stage.addEventListener('pointercancel',up);
setTimeout(function(){document.getElementById('hint').style.display='none';},5000);
show(0);
</script>
"""


def zoom_viewer(image_names, height=520):
    import json

    dark = st.session_state.get("theme") == "dark"
    uris = [D.img_uri(n) for n in image_names if D.img_uri(n)]
    if not uris:
        return
    page = (
        VIEWER.replace("__IMGS__", json.dumps(uris))
        .replace("__SH__", str(height))
        .replace("__BG__", "#0B130E" if dark else "#FFFFFF")
        .replace("__LINE__", "#2E4535" if dark else "#E7D5AE")
        .replace("__GOLD__", "#E3B552" if dark else "#C0902E")
        .replace("__BTN__", "#213428" if dark else "#FFFCF5")
        .replace("__TXT__", "#F3EAD6" if dark else "#0A4A28")
    )
    html_frame(page, height + 120)


# ----------------------------------------------------------------------------
# Cart helpers
# ----------------------------------------------------------------------------
def cart():
    return st.session_state.setdefault("cart", [])


def cart_count():
    return sum(i["qty"] for i in cart())


def line_total(item):
    p = D.product_by_id(item["pid"])
    base = p["sale"] * item["qty"]
    fee = config.CUSTOMIZATION_FEE * item["qty"] if item.get("custom") else 0
    return base + fee


def cart_subtotal():
    return sum(line_total(i) for i in cart())


def delivery_for(subtotal):
    return 0 if subtotal >= config.FREE_DELIVERY_ABOVE or subtotal == 0 else config.DELIVERY_CHARGE


def custom_text(custom):
    return "; ".join(f"{k}: {v}" for k, v in (custom or {}).items())


def item_label(item):
    p = D.product_by_id(item["pid"])
    return f"{item['qty']} x {p['name']} ({item['size']}, {item['color']})"


# ----------------------------------------------------------------------------
# Footer
# ----------------------------------------------------------------------------
def footer():
    ajrak()
    c1, c2, c3 = st.columns([1.3, 1, 1.2])
    with c1:
        st.markdown("#### MardAan")
        st.caption(config.TAGLINE + " Heritage menswear from every corner of Pakistan, delivered to your door.")
    with c2:
        st.markdown("#### Shop")
        for key, label in (("shoes", "Shoes"), ("caps", "Caps & Turbans"), ("waistcoats", "Waistcoats & Jackets"), ("shawls", "Shawls & Chadars")):
            if key in PAGES:
                st.page_link(PAGES[key], label=label)
    with c3:
        st.markdown("#### Help")
        st.caption(
            f"Cash on Delivery. Delivery {config.DELIVERY_DAYS_CITY} in main cities. "
            f"{config.RETURN_DAYS}-day exchange. Customization: {config.CUSTOMIZATION_DAYS}."
        )
        if whatsapp_ready():
            st.link_button("Chat on WhatsApp", whatsapp_link("Assalam o Alaikum, I have a question about MardAan."))
        if config.CONTACT_EMAIL:
            st.caption(config.CONTACT_EMAIL)
    st.markdown(
        f"<div class='foot'><b>MardAan</b> | Punjab &#9670; KPK &#9670; Balochistan &#9670; Sindh &#9670; Gilgit-Baltistan &#9670; Kashmir"
        f"<br>{esc(config.URDU_SLOGAN)}</div>",
        unsafe_allow_html=True,
    )
