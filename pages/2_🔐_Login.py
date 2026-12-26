import streamlit as st
import pyrebase
from ui_theme import inject_global_css, render_brand, render_footer
from auth_session import create_persistent_session, restore_session_from_cookie, flush_pending_cookie_actions

st.set_page_config(page_title="Sign In — KnowledgeGPT", page_icon="🔐", layout="centered")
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
    if st.button("← Home", use_container_width=True, key="login_home_btn"):
        st.switch_page("Home.py")

st.markdown(
    """
    <div class="kg-auth-card kg-fade-up">
        <div class="kg-auth-header">
            <div class="kg-pill" style="margin-bottom:0.4rem;">✦ Welcome Back</div>
            <h1 class="kg-auth-title">Sign in to KnowledgeGPT</h1>
            <p class="kg-auth-subtitle">Continue your AI conversations, flashcards, and saved sessions.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if fb_error:
    st.warning(fb_error)

with st.container(border=True):
    email = st.text_input("Email Address", placeholder="you@example.com", key="login_email")
    show_pw = st.checkbox("Show password", value=False, key="login_show_pw")
    password = st.text_input(
        "Password",
        type="default" if show_pw else "password",
        placeholder="Enter your password",
        key="login_password",
    )

    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)

    if st.button("Sign In →", type="primary", use_container_width=True, key="login_submit"):
        if fb_error:
            st.error("Cannot log in until Firebase is configured in `.streamlit/secrets.toml`.")
        elif not email.strip() or not password:
            st.warning("Please enter both email and password.")
        else:
            try:
                with st.spinner("Signing you in..."):
                    user = auth.sign_in_with_email_and_password(email.strip(), password)
                    uid = user["localId"]
                    id_token = user["idToken"]
                    user_data = db.child("users").child(uid).get(id_token).val() or {}
                    name = user_data.get("name", "User")

                    # Persist signed session in Firestore + browser cookie
                    create_persistent_session(uid, name, email.strip())

                st.success(f"Welcome back, {name}!")
                st.switch_page("pages/3_💡_KnowledgeGPT.py")
            except Exception as e:
                st.error("Login failed. Please check your credentials.")
                st.error(f"Error details: {e}")

# ---------------- Forgot Password ----------------
st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
with st.expander("🔑 Forgot your password?"):
    st.markdown(
        '<p style="font-size:0.88rem;color:#475569;margin-bottom:0.6rem;">'
        "Enter your registered email address and we'll send you a secure Firebase password reset link."
        "</p>",
        unsafe_allow_html=True,
    )
    reset_email = st.text_input(
        "Registered Email",
        value=email,
        placeholder="you@example.com",
        key="reset_email_input",
    )
    if st.button("Send Password Reset Email", use_container_width=True, key="send_reset_btn"):
        if fb_error:
            st.error("Cannot send reset email until Firebase is configured.")
        elif not reset_email.strip():
            st.warning("Please enter your registered email address.")
        else:
            try:
                auth.send_password_reset_email(reset_email.strip())
                st.success(
                    f"Password reset email sent to **{reset_email.strip()}**. "
                    "Please check your inbox (and spam folder)."
                )
            except Exception as e:
                st.error(f"Could not send reset email: {e}")

st.markdown("<div style='height:0.4rem;'></div>", unsafe_allow_html=True)
st.page_link("pages/1_🆕_Signup.py", label="Don't have an account? Create an account →")

render_footer()
