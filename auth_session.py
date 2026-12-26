import datetime
import hashlib
import hmac
import json
import secrets
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from firebase_admin import credentials, firestore

COOKIE_NAME = "kgpt_session"
SESSION_TTL_DAYS = 7
SESSION_MAX_AGE_SECONDS = SESSION_TTL_DAYS * 24 * 60 * 60


def _is_placeholder(value) -> bool:
    if not isinstance(value, str):
        return True
    cleaned = value.strip()
    return not cleaned or cleaned == "..." or cleaned.startswith("YOUR_")


@st.cache_resource
def get_firestore_db():
    """Initialize Firebase Admin SDK once and return a cached Firestore client."""
    import firebase_admin

    if not firebase_admin._apps:
        cred = None
        if "firebase_admin" in st.secrets:
            admin_secrets = dict(st.secrets["firebase_admin"])
            if not any(
                _is_placeholder(admin_secrets.get(k, ""))
                for k in ["project_id", "private_key", "client_email"]
            ):
                try:
                    cred = credentials.Certificate(admin_secrets)
                except Exception as e:
                    st.warning(f"Firebase Admin secrets init failed: {e}")

        if cred is None:
            cred_dir = Path(__file__).resolve().parent / "credentials"
            if cred_dir.is_dir():
                json_files = sorted(cred_dir.glob("*.json"))
                if json_files:
                    try:
                        cred = credentials.Certificate(str(json_files[0]))
                    except Exception as e:
                        st.warning(f"Firebase Admin JSON init failed: {e}")

        if cred is None:
            return None

        try:
            firebase_admin.initialize_app(cred)
        except Exception as e:
            st.warning(f"Firebase Admin init skipped: {e}")
            return None
    return firestore.client()


@st.cache_resource
def _get_signing_key() -> bytes:
    """Derive a server-side HMAC signing key from configured secrets (never hardcoded)."""
    seed_parts = []
    if "auth" in st.secrets and "session_secret" in st.secrets["auth"]:
        seed_parts.append(str(st.secrets["auth"]["session_secret"]))
    if "gcp" in st.secrets and not _is_placeholder(st.secrets["gcp"].get("api_key", "")):
        seed_parts.append(str(st.secrets["gcp"]["api_key"]))
    if "firebase_admin" in st.secrets and not _is_placeholder(st.secrets["firebase_admin"].get("private_key", "")):
        seed_parts.append(str(st.secrets["firebase_admin"]["private_key"]))
    else:
        cred_dir = Path(__file__).resolve().parent / "credentials"
        if cred_dir.is_dir():
            json_files = sorted(cred_dir.glob("*.json"))
            if json_files:
                try:
                    data = json.loads(json_files[0].read_text(encoding="utf-8"))
                    seed_parts.append(str(data.get("private_key", "")))
                except Exception:
                    pass
    if not seed_parts:
        # Ephemeral fallback if running without secrets configured
        seed_parts.append(secrets.token_hex(32))
    material = "|knowledgegpt-session-v1|".join(seed_parts).encode("utf-8")
    return hashlib.sha256(material).digest()


def _sign_session_id(session_id: str) -> str:
    sig = hmac.new(_get_signing_key(), session_id.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{session_id}.{sig}"


def _verify_cookie_token(token: str) -> str | None:
    if not token or "." not in token:
        return None
    parts = token.split(".", 1)
    if len(parts) != 2:
        return None
    session_id, provided_sig = parts
    if not session_id or not provided_sig:
        return None
    expected_sig = hmac.new(_get_signing_key(), session_id.encode("utf-8"), hashlib.sha256).hexdigest()
    if hmac.compare_digest(provided_sig, expected_sig):
        return session_id
    return None


def _utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def create_persistent_session(uid: str, name: str, email: str) -> str:
    """Create a Firestore-backed session and queue setting the signed browser cookie."""
    session_id = secrets.token_urlsafe(32)
    now = _utc_now()
    expires_at = now + datetime.timedelta(days=SESSION_TTL_DAYS)
    signed_token = _sign_session_id(session_id)

    db = get_firestore_db()
    if db is not None:
        try:
            db.collection("sessions").document(session_id).set(
                {
                    "uid": uid,
                    "name": name,
                    "email": email,
                    "created_at": now.isoformat(),
                    "expires_at": expires_at.isoformat(),
                    "revoked": False,
                }
            )
        except Exception as e:
            st.warning(f"Could not persist login session: {e}")

    st.session_state["user_uid"] = uid
    st.session_state["user_name"] = name
    st.session_state["user_email"] = email
    st.session_state["session_id"] = session_id
    st.session_state["_pending_session_cookie"] = signed_token
    st.session_state.pop("_pending_clear_cookie", None)
    return signed_token


def restore_session_from_cookie() -> bool:
    """Restore authenticated user state from the signed browser cookie + Firestore."""
    if st.session_state.get("user_uid"):
        return True

    # If the user just explicitly logged out in this session, do not re-restore.
    if st.session_state.get("_pending_clear_cookie"):
        return False

    try:
        token = st.context.cookies.get(COOKIE_NAME)
    except Exception:
        return False

    if not token:
        return False

    session_id = _verify_cookie_token(token)
    if not session_id:
        return False

    db = get_firestore_db()
    if db is None:
        return False

    try:
        doc_ref = db.collection("sessions").document(session_id)
        doc = doc_ref.get()
        if not doc.exists:
            return False
        data = doc.to_dict() or {}
        if data.get("revoked"):
            return False
        expires_raw = data.get("expires_at", "")
        if expires_raw:
            expires_at = datetime.datetime.fromisoformat(expires_raw.replace("Z", "+00:00"))
            if _utc_now() >= expires_at:
                doc_ref.delete()
                return False
        uid = data.get("uid")
        if not uid:
            return False

        st.session_state["user_uid"] = uid
        st.session_state["user_name"] = data.get("name", "User")
        st.session_state["user_email"] = data.get("email", "")
        st.session_state["session_id"] = session_id
        return True
    except Exception:
        return False


def revoke_persistent_session():
    """Invalidate the Firestore session, clear auth state, and queue clearing the cookie."""
    session_id = st.session_state.get("session_id")
    if not session_id:
        try:
            token = st.context.cookies.get(COOKIE_NAME)
            if token:
                session_id = _verify_cookie_token(token)
        except Exception:
            session_id = None

    if session_id:
        db = get_firestore_db()
        if db is not None:
            try:
                db.collection("sessions").document(session_id).delete()
            except Exception:
                pass

    for k in [
        "user_uid",
        "user_name",
        "user_email",
        "session_id",
        "messages",
        "saved_chats",
        "chats_loaded_for_uid",
        "current_chat_id",
        "current_chat_title",
        "current_chat_created_at",
        "renaming_chat_id",
        "confirm_delete_chat_id",
        "flashcards",
        "flashcard_sets",
        "active_flash_set_index",
        "safety_analyses",
        "feedback_entries",
        "summaries",
        "feedback",
        "_pending_session_cookie",
    ]:
        st.session_state.pop(k, None)

    st.session_state["_pending_clear_cookie"] = True


def flush_pending_cookie_actions():
    """Write or clear the signed session cookie in the parent browser window."""
    if "_pending_session_cookie" in st.session_state:
        token = st.session_state.pop("_pending_session_cookie")
        components.html(
            f"""
            <script>
            try {{
                window.parent.document.cookie = "{COOKIE_NAME}={token}; Path=/; Max-Age={SESSION_MAX_AGE_SECONDS}; SameSite=Lax";
            }} catch (e) {{
                document.cookie = "{COOKIE_NAME}={token}; Path=/; Max-Age={SESSION_MAX_AGE_SECONDS}; SameSite=Lax";
            }}
            </script>
            """,
            height=0,
            width=0,
        )
    elif st.session_state.pop("_pending_clear_cookie", False):
        components.html(
            f"""
            <script>
            try {{
                window.parent.document.cookie = "{COOKIE_NAME}=; Path=/; Max-Age=0; SameSite=Lax";
            }} catch (e) {{
                document.cookie = "{COOKIE_NAME}=; Path=/; Max-Age=0; SameSite=Lax";
            }}
            </script>
            """,
            height=0,
            width=0,
        )
