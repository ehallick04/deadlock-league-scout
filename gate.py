"""gate.py - a password gate for the deployed app."""

import base64
import getpass
import hashlib
import hmac
import os
import secrets
import sys
import time

ITERATIONS = 200_000
ALGORITHM = "pbkdf2"


# --------------------------------------------------------------- hashing


def make_hash(password: str, iterations: int = ITERATIONS) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt,
                                 iterations)
    return "$".join([ALGORITHM, str(iterations),
                     base64.b64encode(salt).decode(),
                     base64.b64encode(digest).decode()])


def check_hash(password: str, stored: str) -> bool:
    """Constant-time comparison against a stored hash."""
    stored = (stored or "").strip()
    if not stored:
        return False
    parts = stored.split("$")
    if len(parts) != 4 or parts[0] != ALGORITHM:
        return hmac.compare_digest(password, stored)
    try:
        iterations = int(parts[1])
        salt = base64.b64decode(parts[2])
        expected = base64.b64decode(parts[3])
    except (ValueError, TypeError):
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt,
                                 iterations)
    return hmac.compare_digest(digest, expected)


# --------------------------------------------------------------- config


def _secret(name, default=None):
    value = os.environ.get(name)
    if value:
        return value
    try:
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return default


def accounts() -> dict:
    """{name: stored_hash}. Empty when no gate is configured."""
    users = _secret("APP_USERS") or {}
    try:
        out = {str(k): str(v) for k, v in dict(users).items()}
    except (TypeError, ValueError):
        out = {}
    shared = _secret("APP_PASSWORD")
    if shared:
        out.setdefault("", str(shared))
    return out


def configured() -> bool:
    return bool(accounts())


# --------------------------------------------------------------- the gate


def require_access() -> None:
    """Stop the script until the visitor signs in. No-op when no gate is set."""
    import streamlit as st

    known = accounts()
    if not known:
        return
    if st.session_state.get("gate_user") is not None:
        return

    multi = [name for name in known if name]
    st.title("Deadlock League Scout")
    st.caption("This app is private. Sign in to continue.")

    with st.form("gate"):
        who = ""
        if multi:
            # Typed, not a dropdown. A list of names would tell anyone who
            # opens the URL which teams use this, which is not theirs to know.
            who = st.text_input("Name you were given")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")

    if submitted:
        name = who.strip().lower() if multi else ""
        lookup = {k.lower(): v for k, v in known.items()}
        stored = lookup.get(name, "")
        # a failed attempt costs a moment: not real rate limiting, since a new
        # browser session resets it, but enough to make guessing tedious
        time.sleep(0.5)
        # One message for a wrong name and a wrong password alike, so the form
        # cannot be used to find out which names exist.
        if stored and check_hash(password, stored):
            st.session_state["gate_user"] = name or "signed in"
            st.rerun()
        st.error("That did not work.")

    st.stop()


def current_user():
    import streamlit as st
    return st.session_state.get("gate_user")


def sign_out_button() -> None:
    """A way out, for shared machines."""
    import streamlit as st

    if not configured() or current_user() is None:
        return
    who = current_user()
    label = f"Sign out ({who})" if who != "signed in" else "Sign out"
    if st.sidebar.button(label):
        del st.session_state["gate_user"]
        st.rerun()


# --------------------------------------------------------------- CLI


def main() -> int:
    if len(sys.argv) > 1:
        # Avoid this: a password typed as an argument is kept in shell history.
        password = sys.argv[1]
        print("warning: that password is now in your shell history",
              file=sys.stderr)
    else:
        password = getpass.getpass("Password to hash: ")
        if password != getpass.getpass("Again: "):
            print("those did not match", file=sys.stderr)
            return 1
    if len(password) < 8:
        print("use at least 8 characters", file=sys.stderr)
        return 1
    print()
    print("Paste into .streamlit/secrets.toml, or the Secrets box on")
    print("Streamlit Community Cloud:")
    print()
    print(f'APP_PASSWORD = "{make_hash(password)}"')
    print()
    print("For one password per team instead:")
    print()
    print("[APP_USERS]")
    print(f'melee-creeps = "{make_hash(password)}"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
