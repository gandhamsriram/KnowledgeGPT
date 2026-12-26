import re
import streamlit as st
import pyrebase
from ui_theme import inject_global_css, render_brand, render_footer, check_password_strength

st.set_page_config(page_title="Sign Up — KnowledgeGPT", page_icon="🆕", layout="centered")
inject_global_css()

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
        <div class="kg-auth-header">
            <div class="kg-pill" style="margin-bottom:0.4rem;">✦ Free Account</div>
            <h1 class="kg-auth-title">Create your account</h1>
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

                    # Store in session
                    st.session_state["user_uid"] = uid
                    st.session_state["user_name"] = name.strip()
                    st.session_state["user_email"] = email.strip()

                st.success("Signup successful! Redirecting to your workspace...")
                st.switch_page("pages/3_💡_KnowledgeGPT.py")
            except Exception as e:
                st.error(f"Signup failed: {e}")

st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
st.page_link("pages/2_🔐_Login.py", label="Already have an account? Sign in →")

render_footer()
