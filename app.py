import html
import time
from pathlib import Path

import streamlit as st

import generator
import ui
import vault

ROOT = Path(__file__).parent
LOGO = str(ROOT / "static" / "python-password-room-logo.svg")
MARK = str(ROOT / "static" / "python-password-room-mark.svg")
IDLE_LIMIT_SECONDS = 300
MIN_MASTER_LENGTH = 12

st.set_page_config(
    page_title="Python Password Room",
    page_icon=":material/lock:",
    layout="wide",
    initial_sidebar_state="expanded",
)
ui.inject_css()


def esc(text):
    return html.escape(text or "")


# ---------- session ----------

def lock_vault():
    for key in ("fernet", "generated"):
        st.session_state.pop(key, None)


def check_idle_timeout():
    """Auto-lock after inactivity. Streamlit only runs on interaction,
    so this is checked on the next click, not by a background timer."""
    now = time.time()
    last = st.session_state.get("last_active", now)
    if "fernet" in st.session_state and now - last > IDLE_LIMIT_SECONDS:
        lock_vault()
        st.session_state["notice"] = "Vault locked after 5 minutes of inactivity."
    st.session_state["last_active"] = now


def toggle(key):
    st.session_state[key] = not st.session_state.get(key, False)


# ---------- lock screen ----------

def auth_screen():
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.html('<div style="height:12vh"></div>')
        st.image(LOGO, width=240)
        notice = st.session_state.pop("notice", None)

        if not vault.vault_exists():
            st.title("Create your vault")
            st.html(
                '<p class="vp-lede">Choose a master password. There is no recovery, '
                "so if you forget it the saved data cannot be opened again.</p>"
            )
            with st.form("create_vault", border=False):
                p1 = st.text_input("Master password", type="password")
                p2 = st.text_input("Confirm master password", type="password")
                submitted = st.form_submit_button("Create vault", type="primary", width="stretch")
            if submitted:
                if len(p1) < MIN_MASTER_LENGTH:
                    st.error(f"Use at least {MIN_MASTER_LENGTH} characters.")
                elif p1 != p2:
                    st.error("Passwords do not match.")
                else:
                    with st.spinner("Deriving key"):
                        st.session_state["fernet"] = vault.create_vault(p1)
                    st.rerun()
        else:
            st.title("Unlock vault")
            st.html(
                '<p class="vp-lede">Everything is encrypted on this machine '
                "with your master password.</p>"
            )
            if notice:
                st.info(notice)
            with st.form("unlock_vault", border=False):
                password = st.text_input("Master password", type="password")
                submitted = st.form_submit_button("Unlock", type="primary", width="stretch")
            if submitted:
                unlocked = False
                try:
                    with st.spinner("Deriving key"):
                        st.session_state["fernet"] = vault.unlock_vault(password)
                    unlocked = True
                except vault.WrongMasterPassword:
                    st.error("Wrong master password.")
                if unlocked:
                    st.rerun()


# ---------- generator ----------

def regenerate():
    st.session_state["generated"] = None


def send_to_add(password):
    st.session_state["add_password"] = password
    st.session_state["goto_add"] = True


def generator_page():
    if st.session_state.pop("goto_add", False):
        st.switch_page(add_pg)

    st.title("Generator")
    controls, result = st.columns([5, 7], gap="large")

    with controls:
        length = st.slider("Length", 8, 64, 20)
        lower = st.checkbox("Lowercase (a-z)", True)
        upper = st.checkbox("Uppercase (A-Z)", True)
        digits = st.checkbox("Numbers (0-9)", True)
        symbols = st.checkbox("Symbols (!@#...)", True)
        no_ambiguous = st.checkbox("Skip look-alikes (O, 0, l, 1, I)", False)

    sig = (length, lower, upper, digits, symbols, no_ambiguous)
    gen = st.session_state.get("generated")

    with result:
        if gen is None or gen["sig"] != sig:
            try:
                gen = {
                    "sig": sig,
                    "password": generator.generate_password(*sig),
                    "bits": generator.estimate_entropy(*sig),
                }
                st.session_state["generated"] = gen
            except ValueError as exc:
                st.session_state["generated"] = None
                st.error(str(exc))
                return

        ui.password_card(gen["password"], gen["bits"])
        b1, b2, _ = st.columns([1, 1, 0.6])
        b1.button("Regenerate", type="primary", icon=":material/refresh:",
                  on_click=regenerate, width="stretch")
        b2.button("Use in new entry", icon=":material/add:",
                  on_click=send_to_add, args=(gen["password"],), width="stretch")


# ---------- add ----------

def quick_generate():
    st.session_state["add_password"] = generator.generate_password(20)


def save_entry():
    ss = st.session_state
    site = ss.get("add_site", "").strip()
    user = ss.get("add_user", "").strip()
    pw = ss.get("add_password", "")
    notes = ss.get("add_notes", "").strip()

    if not site or not pw:
        ss["add_msg"] = ("error", "Website and password are required.")
        return

    vault.add_entry(ss["fernet"], site, user, pw, notes)
    for key in ("add_site", "add_user", "add_password", "add_notes"):
        ss[key] = ""
    ss["add_msg"] = ("success", f"Saved {site}.")


def add_page():
    st.title("Add entry")
    form, _ = st.columns([3, 2], gap="large")
    with form:
        msg = st.session_state.pop("add_msg", None)
        if msg:
            getattr(st, msg[0])(msg[1])

        st.text_input("Website", key="add_site", placeholder="github.com")
        st.text_input("Username or email", key="add_user")
        st.text_input("Password", key="add_password", type="password")
        st.text_area("Notes", key="add_notes", height=88)

        b1, b2 = st.columns(2)
        b1.button("Generate password", icon=":material/refresh:",
                  on_click=quick_generate, width="stretch")
        b2.button("Save to vault", type="primary", on_click=save_entry, width="stretch")


# ---------- vault ----------

def delete_entry(entry_id):
    vault.delete_entry(entry_id)
    for prefix in ("open_", "edit_", "del_"):
        st.session_state.pop(f"{prefix}{entry_id}", None)


def entry_row(fernet, e):
    eid = e["id"]
    open_key, edit_key, del_key = f"open_{eid}", f"edit_{eid}", f"del_{eid}"
    is_open = st.session_state.get(open_key, False)

    c1, c2, c3 = st.columns([3, 3, 1.2], vertical_alignment="center")
    c1.html(f'<div class="vp-site">{esc(e["website"])}</div>')
    c2.html(f'<div class="vp-user">{esc(e["username"])}</div>')
    c3.button(
        "Close" if is_open else "Open",
        key=f"toggle_{eid}",
        type="tertiary",
        icon=":material/expand_more:" if is_open else ":material/chevron_right:",
        on_click=toggle,
        args=(open_key,),
        width="stretch",
    )

    if is_open:
        ui.password_card(e["password"])
        if e.get("notes"):
            st.html(f'<div class="vp-note">{esc(e["notes"])}</div>')

        a1, a2, _ = st.columns([0.9, 0.9, 3.4])
        a1.button("Edit", key=f"editbtn_{eid}", icon=":material/edit:",
                  on_click=toggle, args=(edit_key,), width="stretch")
        a2.button("Delete", key=f"delbtn_{eid}", icon=":material/delete:",
                  on_click=toggle, args=(del_key,), width="stretch")

        if st.session_state.get(del_key):
            st.html('<div class="vp-meta">Delete this entry permanently?</div>')
            d1, d2, _ = st.columns([0.9, 0.9, 3.4])
            d1.button("Delete entry", key=f"confirm_{eid}", type="primary",
                      on_click=delete_entry, args=(eid,), width="stretch")
            d2.button("Cancel", key=f"cancel_{eid}",
                      on_click=toggle, args=(del_key,), width="stretch")

        if st.session_state.get(edit_key):
            with st.form(f"form_{eid}"):
                w = st.text_input("Website", e["website"])
                u = st.text_input("Username or email", e["username"])
                p = st.text_input("Password", e["password"], type="password")
                n = st.text_area("Notes", e.get("notes", ""))
                if st.form_submit_button("Update", type="primary"):
                    if w.strip() and p:
                        vault.update_entry(fernet, eid, w.strip(), u.strip(), p, n.strip())
                        st.session_state[edit_key] = False
                        st.rerun()
                    else:
                        st.error("Website and password are required.")

    st.html('<div class="vp-hr"></div>')


def vault_page():
    fernet = st.session_state["fernet"]
    st.title("Vault")
    query = st.text_input("Search", placeholder="Search", label_visibility="collapsed",
                          icon=":material/search:")
    entries = vault.list_entries(fernet, query)

    if not entries:
        if query:
            st.html('<p class="vp-lede">No entries match your search.</p>')
        else:
            st.html('<p class="vp-lede">Nothing saved yet.</p>')
            st.page_link(add_pg, label="Add your first entry", icon=":material/add:")
        return

    st.html(f'<div class="vp-meta">{len(entries)} {"entry" if len(entries) == 1 else "entries"}</div>')
    st.html('<div class="vp-hr"></div>')
    for e in entries:
        entry_row(fernet, e)


# ---------- shell ----------

generator_pg = st.Page(generator_page, title="Generator", icon=":material/key:",
                       url_path="generator", default=True)
vault_pg = st.Page(vault_page, title="Vault", icon=":material/lock:", url_path="vault")
add_pg = st.Page(add_page, title="Add entry", icon=":material/add:", url_path="add")


def main():
    check_idle_timeout()

    if "fernet" not in st.session_state:
        auth_screen()
        st.stop()

    st.logo(LOGO, icon_image=MARK, size="large")
    page = st.navigation([generator_pg, vault_pg, add_pg])

    with st.sidebar:
        n = vault.count_entries()
        st.html(f'<div class="vp-meta">Unlocked &middot; {n} {"entry" if n == 1 else "entries"}</div>')
        st.button("Lock vault", on_click=lock_vault, icon=":material/lock:", width="stretch")
        st.html(
            '<p class="vp-meta">Learning project, not security audited. '
            "Keep your most critical accounts out of it.</p>"
        )

    page.run()


main()
