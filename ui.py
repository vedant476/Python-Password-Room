"""Visual layer for Python Password Room: global CSS and the password readout card."""
import base64
import html
import json
import math
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

import generator

STATIC = Path(__file__).parent / "static"

# One signature: every password is drawn with its characters colored by class.
LETTER, DIGIT, SYMBOL = "#ededed", "#d9a548", "#7ea6c9"

GLOBAL_CSS = """
<style>
[data-testid="stMainBlockContainer"] { max-width: 1040px; padding: 48px 40px 96px; }
[data-testid="stSidebar"] { width: 264px !important; min-width: 264px !important; }

/* Primary action: off white with dark text, the accent stays for selection and figures */
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-primaryFormSubmit"] {
  background-color: #ededed; border-color: #ededed; color: #141415;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.5);
}
button[data-testid="stBaseButton-primary"]:hover,
button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background-color: #d4d4d6; border-color: #d4d4d6; color: #141415;
}
button[data-testid="stBaseButton-primary"] p,
button[data-testid="stBaseButton-primaryFormSubmit"] p { color: #141415; }

.vp-site { font-size: 15px; line-height: 24px; font-weight: 500; color: #ededed; word-break: break-word; }
.vp-user { font-size: 13px; line-height: 24px; color: #a1a1a6; font-family: "Geist Mono", ui-monospace, monospace; word-break: break-word; }
.vp-meta { font-size: 12px; line-height: 16px; color: #85858b; font-family: "Geist Mono", ui-monospace, monospace; }
.vp-note { font-size: 14px; line-height: 20px; color: #a1a1a6; }
.vp-hr { height: 1px; background: rgba(237, 237, 237, 0.08); }
.vp-lede { font-size: 14px; line-height: 20px; color: #a1a1a6; max-width: 32rem; }
</style>
"""


def inject_css():
    st.html(GLOBAL_CSS)


@st.cache_resource
def _mono_font_css():
    faces = []
    for weight in (400, 500):
        data = (STATIC / f"geist-mono-latin-{weight}-normal.woff2").read_bytes()
        b64 = base64.b64encode(data).decode()
        faces.append(
            "@font-face{font-family:'Geist Mono';font-weight:%d;"
            "src:url(data:font/woff2;base64,%s) format('woff2')}" % (weight, b64)
        )
    return "".join(faces)


_CARD_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:transparent;color:#ededed;
  font-family:'Geist Mono',ui-monospace,Menlo,Consolas,monospace;-webkit-font-smoothing:antialiased}
.card{height:100%;display:flex;flex-direction:column;background:#19191b;
  border:1px solid rgba(237,237,237,.08);border-radius:14px;padding:24px;overflow:hidden}
.pw{font-size:__SIZE__px;line-height:1.4;font-weight:400;word-break:break-all;flex:1 1 auto}
.l{color:#ededed}.d{color:#d9a548}.s{color:#7ea6c9}
.row{display:flex;align-items:center;justify-content:space-between;margin-top:16px;gap:16px}
.legend{display:flex;gap:16px;font-size:12px;line-height:16px;color:#85858b}
.legend i{display:inline-block;width:6px;height:6px;border-radius:50%;margin-right:6px;vertical-align:middle}
button{font:inherit;font-size:13px;height:32px;padding:0 12px;border-radius:8px;
  border:1px solid rgba(237,237,237,.14);background:#232325;color:#ededed;cursor:pointer;
  transition:background-color 150ms cubic-bezier(.22,1,.36,1)}
button:hover{background:#2c2c2f}
button:active{transform:scale(.98)}
button:focus-visible{outline:2px solid #d9a548;outline-offset:2px}
.ent{margin-top:20px;padding-top:16px;border-top:1px solid rgba(237,237,237,.08)}
.ent .top{display:flex;align-items:baseline;justify-content:space-between}
.fig{font-size:28px;line-height:1;font-weight:500;font-variant-numeric:tabular-nums;color:#d9a548}
.unit{font-size:12px;color:#85858b;margin-left:8px}
.lab{font-size:12px;color:#a1a1a6}
.track{height:4px;background:#232325;border-radius:2px;margin-top:12px}
.fill{height:100%;background:#d9a548;border-radius:2px}
"""


def _colorize(password):
    parts = []
    for ch in password:
        cls = "d" if ch.isdigit() else "l" if ch.isalpha() else "s"
        parts.append(f'<span class="{cls}">{html.escape(ch)}</span>')
    return "".join(parts)


def password_card(password, bits=None):
    """Render a password in a self contained card with a Copy button.

    It lives in its own iframe, so the password is never parsed as markdown
    or math, and the page fonts do not matter. With bits, an entropy readout
    and meter are added.
    """
    n = len(password)
    size = 30 if n <= 20 else 24 if n <= 32 else 20 if n <= 48 else 18
    chars_per_line = max(1, int(440 / (size * 0.6)))
    lines = math.ceil(n / chars_per_line)
    height = 48 + lines * round(size * 1.4) + 16 + 32 + 2
    meter = ""
    if bits is not None:
        height += 20 + 16 + 28 + 12 + 4 + 8
        pct = min(bits / 128, 1) * 100
        meter = (
            '<div class="ent"><div class="top"><div>'
            f'<span class="fig">{bits:.0f}</span><span class="unit">bits of entropy</span></div>'
            f'<span class="lab">{generator.strength_label(bits)}</span></div>'
            f'<div class="track"><div class="fill" style="width:{pct:.0f}%"></div></div></div>'
        )

    legend = (
        '<div class="legend">'
        f'<span><i style="background:{LETTER}"></i>letters</span>'
        f'<span><i style="background:{DIGIT}"></i>digits</span>'
        f'<span><i style="background:{SYMBOL}"></i>symbols</span></div>'
    )
    js_value = json.dumps(password).replace("</", "<\\/")
    doc = (
        "<style>" + _mono_font_css() + _CARD_CSS.replace("__SIZE__", str(size)) + "</style>"
        '<div class="card">'
        f'<div class="pw" role="textbox" aria-readonly="true" aria-label="Password">{_colorize(password)}</div>'
        f'<div class="row">{legend}<button id="copy" type="button">Copy</button></div>'
        f"{meter}</div>"
        "<script>"
        f"const pw={js_value};"
        "const b=document.getElementById('copy');"
        "b.onclick=async()=>{try{await navigator.clipboard.writeText(pw)}catch(e){"
        "const t=document.createElement('textarea');t.value=pw;document.body.appendChild(t);"
        "t.select();document.execCommand('copy');t.remove()}"
        "b.textContent='Copied';setTimeout(()=>{b.textContent='Copy'},1600)};"
        "</script>"
    )
    components.html(doc, height=height)
