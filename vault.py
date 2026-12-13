"""Encrypted credential storage for Python Password Room.

Design:
- The master password is never stored.
- A random salt + Scrypt turns the master password into a 32 byte key.
- A small known token is encrypted with that key. Unlocking means
  decrypting this token. If it fails, the password is wrong.
- Every credential (website, username, password, notes) is encrypted
  as one Fernet blob. SQLite only ever sees ciphertext.
"""
import base64
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

DB_PATH = Path(
    os.environ.get(
        "PYTHON_PASSWORD_ROOM_DB",
        os.environ.get("VAULTPY_DB", "vault.db"),
    )
)

_VERIFIER = b"vaultpy-vault-ok"
_SALT_BYTES = 16
_SCRYPT_N = 2**15
_SCRYPT_R = 8
_SCRYPT_P = 1


class WrongMasterPassword(Exception):
    """Raised when the master password fails to unlock the vault."""


@contextmanager
def _db():
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _db() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS meta "
            "(key TEXT PRIMARY KEY, value BLOB NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS entries ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "blob BLOB NOT NULL, created_at REAL NOT NULL)"
        )
    try:
        os.chmod(DB_PATH, 0o600)
    except OSError:
        pass


def _derive_key(master_password: str, salt: bytes) -> bytes:
    kdf = Scrypt(salt=salt, length=32, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P)
    return base64.urlsafe_b64encode(kdf.derive(master_password.encode("utf-8")))


def vault_exists() -> bool:
    init_db()
    with _db() as conn:
        row = conn.execute("SELECT 1 FROM meta WHERE key = 'salt'").fetchone()
    return row is not None


def create_vault(master_password: str) -> Fernet:
    init_db()
    salt = os.urandom(_SALT_BYTES)
    fernet = Fernet(_derive_key(master_password, salt))
    with _db() as conn:
        conn.execute("INSERT INTO meta (key, value) VALUES ('salt', ?)", (salt,))
        conn.execute(
            "INSERT INTO meta (key, value) VALUES ('verifier', ?)",
            (fernet.encrypt(_VERIFIER),),
        )
    return fernet


def unlock_vault(master_password: str) -> Fernet:
    with _db() as conn:
        salt = conn.execute("SELECT value FROM meta WHERE key = 'salt'").fetchone()
        verifier = conn.execute(
            "SELECT value FROM meta WHERE key = 'verifier'"
        ).fetchone()
    if salt is None or verifier is None:
        raise WrongMasterPassword("No vault found.")

    fernet = Fernet(_derive_key(master_password, salt[0]))
    try:
        if fernet.decrypt(verifier[0]) != _VERIFIER:
            raise WrongMasterPassword("Wrong master password.")
    except InvalidToken:
        raise WrongMasterPassword("Wrong master password.") from None
    return fernet


def _encrypt(fernet: Fernet, data: dict) -> bytes:
    return fernet.encrypt(json.dumps(data).encode("utf-8"))


def _decrypt(fernet: Fernet, blob: bytes) -> dict:
    return json.loads(fernet.decrypt(blob).decode("utf-8"))


def add_entry(fernet, website, username, password, notes=""):
    data = {
        "website": website,
        "username": username,
        "password": password,
        "notes": notes,
    }
    with _db() as conn:
        cur = conn.execute(
            "INSERT INTO entries (blob, created_at) VALUES (?, ?)",
            (_encrypt(fernet, data), time.time()),
        )
        return cur.lastrowid


def list_entries(fernet, query=""):
    """Decrypt all entries in memory and filter by website/username."""
    with _db() as conn:
        rows = conn.execute("SELECT id, blob FROM entries").fetchall()

    q = query.strip().lower()
    entries = []
    for entry_id, blob in rows:
        data = _decrypt(fernet, blob)
        data["id"] = entry_id
        if q and q not in data["website"].lower() and q not in data["username"].lower():
            continue
        entries.append(data)
    entries.sort(key=lambda e: e["website"].lower())
    return entries


def count_entries():
    with _db() as conn:
        return conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]


def update_entry(fernet, entry_id, website, username, password, notes=""):
    data = {
        "website": website,
        "username": username,
        "password": password,
        "notes": notes,
    }
    with _db() as conn:
        conn.execute(
            "UPDATE entries SET blob = ? WHERE id = ?",
            (_encrypt(fernet, data), entry_id),
        )


def delete_entry(entry_id):
    with _db() as conn:
        conn.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
