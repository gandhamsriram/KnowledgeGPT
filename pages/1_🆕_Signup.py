import json
import re
import streamlit as st
import pyrebase
from ui_theme import inject_global_css, render_brand, render_footer, check_password_strength
from auth_session import create_persistent_session, restore_session_from_cookie, flush_pending_cookie_actions

st.set_page_config(page_title="Sign Up — KnowledgeGPT", page_icon="🆕", layout="centered")
inject_global_css()
flush_pending_cookie_actions()

if restore_session_from_cookie():
    st.switch_page("pages/3_💡_KnowledgeGPT.py")

REQUIRED_FIREBASE_KEYS = [
    "apiKey",
    "authDomain",
    "databaseURL",
    "projectId",
    "storageBucket",
    "messagingSenderId",
    "appId",
]


def is_placeholder(value):
    if not isinstance(value, str):
        return True
    cleaned = value.strip()
    return not cleaned or cleaned == "..." or cleaned.startswith("YOUR_")


def is_valid_email(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()))


def get_friendly_signup_error(err: Exception) -> tuple[str, bool]:
    """Return a clean, user-friendly message and whether the email already exists."""
    raw_candidates = [str(err)]
    if hasattr(err, "strerror") and err.strerror:
        raw_candidates.append(str(err.strerror))

    error_code = ""
    for candidate in raw_candidates:
        if "{" in candidate:
            try:
                payload = json.loads(candidate[candidate.index("{"):])
                msg = payload.get("error", {}).get("message", "")
                if msg:
                    error_code = msg.split(":")[0].strip().upper()
                    break
            except Exception:
                pass

    combined = f"{error_code} " + " ".join(raw_candidates).upper()

    if "EMAIL_EXISTS" in combined:
        return (
            "This email address is already registered. Please sign in or use another email address.",
            True,
        )
    if "INVALID_EMAIL" in combined:
        return ("Please enter a valid email address.", False)
    if "WEAK_PASSWORD" in combined:
        return (
            "Your password is too weak. Please choose a stronger password with at least 8 characters.",
            False,
        )
    if "OPERATION_NOT_ALLOWED" in combined:
        return (
            "Email and password sign-up is currently unavailable. Please try again later.",
            False,
        )
    if "TOO_MANY_ATTEMPTS_TRY_LATER" in combined:
        return ("Too many attempts. Please wait a few minutes and try again.", False)
    if "USER_DISABLED" in combined:
        return ("This account has been disabled. Please contact support.", False)
    if "NETWORK" in combined or "CONNECTION" in combined or "TIMEOUT" in combined:
        return (
            "Unable to connect right now. Please check your internet connection and try again.",
            False,
        )
    if "API_KEY_INVALID" in combined:
        return (
            "Authentication service is temporarily unavailable. Please try again later.",
            False,
        )
    return (
        "We couldn't create your account right now. Please check your details and try again.",
        False,
    )


def init_pyrebase():
    if "firebase" not in st.secrets:
        return None, None, "Missing `[firebase]` section in `.streamlit/secrets.toml`."
    fb_secrets = st.secrets["firebase"]
    missing = [k for k in REQUIRED_FIREBASE_KEYS if k not in fb_secrets or is_placeholder(fb_secrets[k])]
    if missing:
        return None, None, f"Please configure valid Firebase credentials in `.streamlit/secrets.toml` (missing/placeholder: {', '.join(missing)})."
    firebase_config = {k: fb_secrets[k] for k in REQUIRED_FIREBASE_KEYS}
    try:
        firebase = pyrebase.initialize_app(firebase_config)
        return firebase.auth(), firebase.database(), None
    except Exception as e:
        return None, None, f"Firebase initialization failed: {e}"


auth, db, fb_error = init_pyrebase()

# Top mini bar
top_l, top_r = st.columns([3, 1.3])
with top_l:
    render_brand("AI Learning Workspace")
with top_r:
    if st.button("← Home", use_container_width=True, key="signup_home_btn"):
        st.switch_page("Home.py")

st.markdown(
    """
    <div class="kg-auth-card kg-fade-up">
        <div class="kg-auth-header" style="margin-bottom:0;">
            <h1 class="kg-auth-title" style="margin-top:0;">Create your account</h1>
            <p class="kg-auth-subtitle">Start learning with Gemini AI, flashcards, and cloud history.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if fb_error:
    st.warning(fb_error)

with st.container(border=True):
    name = st.text_input("Full Name", placeholder="e.g. Alex Morgan", key="signup_name")
    email = st.text_input("Email Address", placeholder="you@example.com", key="signup_email")

    show_pw = st.checkbox("Show passwords", value=False, key="signup_show_pw")
    pw_type = "default" if show_pw else "password"

    password = st.text_input(
        "Password",
        type=pw_type,
        placeholder="Minimum 8 characters",
        key="signup_password",
    )

    # Live password strength indicator & criteria
    score, strength_label, strength_color, checks = check_password_strength(password)
    width_pct = int((score / 5) * 100) if password else 0
    pills_html = "".join(
        f'<span class="kg-criterion {"ok" if ok else ""}">{"✓" if ok else "○"} {label}</span>'
        for label, ok in checks.items()
    )
    st.markdown(
        f"""
        <div style="display:flex;justify-content:space-between;align-items:center;font-size:0.8rem;margin-top:-0.35rem;">
            <span style="color:#64748B;font-weight:500;">Password strength</span>
            <span style="color:{strength_color};font-weight:700;">{strength_label}</span>
        </div>
        <div class="kg-strength-track">
            <div class="kg-strength-fill" style="width:{width_pct}%;background-color:{strength_color};"></div>
        </div>
        <div class="kg-criteria-grid">{pills_html}</div>
        """,
        unsafe_allow_html=True,
    )

    confirm_password = st.text_input(
        "Confirm Password",
        type=pw_type,
        placeholder="Re-enter your password",
        key="signup_confirm_password",
    )

    if confirm_password:
        if password == confirm_password:
            st.markdown(
                '<p style="font-size:0.82rem;color:#059669;font-weight:600;margin-top:-0.35rem;">✓ Passwords match</p>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<p style="font-size:0.82rem;color:#DC2626;font-weight:600;margin-top:-0.35rem;">✕ Passwords do not match</p>',
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)

    if st.button("Create Account →", type="primary", use_container_width=True, key="signup_submit"):
        st.session_state["signup_email_exists"] = False
        if fb_error:
            st.error("Cannot sign up until Firebase is configured in `.streamlit/secrets.toml`.")
        elif not name.strip() or not email.strip() or not password or not confirm_password:
            st.warning("Please fill in all fields.")
        elif not is_valid_email(email):
            st.error("Please enter a valid email address.")
        elif len(password) < 8:
            st.error("Password must be at least 8 characters long.")
        elif password != confirm_password:
            st.error("Passwords do not match.")
        else:
            try:
                with st.spinner("Creating your KnowledgeGPT account..."):
                    user = auth.create_user_with_email_and_password(email.strip(), password)
                    uid = user["localId"]
                    id_token = user["idToken"]
                    db.child("users").child(uid).set(
                        {"name": name.strip(), "email": email.strip()}, id_token
                    )

                    # Persist signed session in Firestore + browser cookie
                    create_persistent_session(uid, name.strip(), email.strip())
                    st.session_state.pop("signup_email_exists", None)

                st.success("Signup successful! Redirecting to your workspace...")
                st.switch_page("pages/3_💡_KnowledgeGPT.py")
            except Exception as e:
                friendly_msg, is_exists = get_friendly_signup_error(e)
                st.error(friendly_msg)
                if is_exists:
                    st.session_state["signup_email_exists"] = True

    if st.session_state.get("signup_email_exists"):
        if st.button("Sign In", type="primary", use_container_width=True, key="signup_goto_login"):
            st.session_state.pop("signup_email_exists", None)
            st.switch_page("pages/2_🔐_Login.py")

st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
st.page_link("pages/2_🔐_Login.py", label="Already have an account? Sign in →")

render_footer()
