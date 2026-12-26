from pathlib import Path
import streamlit as st
from ui_theme import inject_global_css, render_brand, render_footer, image_to_base64

st.set_page_config(
    page_title="KnowledgeGPT — Your Knowledge. Your AI.",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

inject_global_css()

# Load generated hero background image if available
hero_img_path = Path(__file__).resolve().parent / "assets" / "hero_bg.png"
hero_b64 = image_to_base64(hero_img_path)

if hero_b64:
    hero_bg_css = (
        f"background-image: "
        f"linear-gradient(120deg, rgba(255,255,255,0.92) 0%, rgba(238,242,255,0.78) 52%, rgba(219,234,254,0.58) 100%), "
        f"url('data:image/png;base64,{hero_b64}'); "
        f"background-size: cover; background-position: center;"
    )
else:
    hero_bg_css = (
        "background: linear-gradient(135deg, #FFFFFF 0%, #EEF2FF 50%, #DBEAFE 100%);"
    )

# Hide sidebar toggle clutter slightly on landing while keeping navigation accessible
st.markdown(
    f"""
    <style>
    .kg-hero {{
        {hero_bg_css}
        border: 1px solid rgba(199, 210, 254, 0.75);
        border-radius: 28px;
        padding: 4.2rem 3.4rem;
        margin: 0.75rem 0 2.4rem 0;
        box-shadow: 0 24px 60px rgba(79, 70, 229, 0.10);
        backdrop-filter: blur(12px);
    }}
    .kg-hero-title {{
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
        font-size: clamp(2.1rem, 4.2vw, 3.4rem);
        font-weight: 800;
        line-height: 1.12;
        letter-spacing: -0.03em;
        color: #0F172A;
        max-width: 780px;
        margin: 0 0 1.1rem 0;
    }}
    .kg-gradient-text {{
        background: linear-gradient(135deg, #4F46E5 0%, #2563EB 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}
    .kg-hero-desc {{
        font-size: 1.12rem;
        line-height: 1.65;
        color: #334155;
        max-width: 620px;
        margin: 0 0 1.8rem 0;
    }}
    .kg-trust-strip {{
        display: flex;
        flex-wrap: wrap;
        gap: 1.2rem;
        align-items: center;
        padding-top: 1.2rem;
        margin-top: 1.6rem;
        border-top: 1px solid rgba(148, 163, 184, 0.25);
        color: #475569;
        font-size: 0.86rem;
        font-weight: 600;
    }}
    .kg-section-title {{
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
        font-size: 1.75rem;
        font-weight: 800;
        color: #0F172A;
        text-align: center;
        margin: 0.4rem 0 0.4rem 0;
    }}
    .kg-section-sub {{
        text-align: center;
        color: #64748B;
        font-size: 1rem;
        max-width: 600px;
        margin: 0 auto 2rem auto;
    }}
    .kg-step-card {{
        background: rgba(255, 255, 255, 0.86);
        border: 1px solid #E2E8F0;
        border-radius: 18px;
        padding: 1.4rem 1.5rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
    }}
    .kg-step-num {{
        display: inline-flex;
        width: 30px;
        height: 30px;
        border-radius: 999px;
        background: linear-gradient(135deg, #4F46E5, #3B82F6);
        color: #FFFFFF;
        font-weight: 700;
        font-size: 0.85rem;
        align-items: center;
        justify-content: center;
        margin-bottom: 0.7rem;
    }}
    @media (max-width: 768px) {{
        .kg-hero {{ padding: 2.4rem 1.5rem; border-radius: 20px; }}
        .kg-hero-desc {{ font-size: 1rem; }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------- Top Navigation Bar ----------------
nav_left, nav_spacer, nav_signin, nav_signup = st.columns([3.5, 4.1, 1.15, 1.25])
with nav_left:
    render_brand("AI Learning Workspace")
with nav_signin:
    if st.button("Sign In", use_container_width=True, key="nav_signin_btn"):
        st.switch_page("pages/2_🔐_Login.py")
with nav_signup:
    if st.button("Get Started", type="primary", use_container_width=True, key="nav_signup_btn"):
        st.switch_page("pages/1_🆕_Signup.py")

# ---------------- Hero Section ----------------
st.markdown(
    """
    <div class="kg-hero kg-fade-up">
        <div class="kg-pill">✦ Powered by Gemini AI · Firebase · Hugging Face</div>
        <h1 class="kg-hero-title">
            Your Knowledge. Your AI.<br>
            <span class="kg-gradient-text">One Intelligent Space.</span>
        </h1>
        <p class="kg-hero-desc">
            Ask complex questions, generate study flashcards, summarize lengthy documents,
            and monitor responsible AI safety — all inside one clean, secure workspace
            synced to your personal cloud account.
        </p>
        <div class="kg-trust-strip">
            <span>✓ Multi-turn Gemini AI Chat</span>
            <span>✓ Secure Firebase Auth</span>
            <span>✓ Cloud Firestore History</span>
            <span>✓ Local Hugging Face Summarizer</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Hero CTA Buttons
cta1, cta2, cta3 = st.columns([1.45, 1.3, 5.25])
with cta1:
    if st.button("Get Started Free →", type="primary", use_container_width=True, key="hero_get_started"):
        st.switch_page("pages/1_🆕_Signup.py")
with cta2:
    if st.button("Sign In", use_container_width=True, key="hero_sign_in"):
        st.switch_page("pages/2_🔐_Login.py")

# ---------------- Features Section ----------------
st.markdown("<div style='height:2rem;'></div>", unsafe_allow_html=True)
st.markdown('<h2 class="kg-section-title">Everything you need to learn smarter</h2>', unsafe_allow_html=True)
st.markdown(
    '<p class="kg-section-sub">A cohesive suite of AI tools designed for students, researchers, and lifelong learners.</p>',
    unsafe_allow_html=True,
)

features = [
    ("🧠", "AI-Generated Explanations", "Have natural, multi-turn conversations powered by Google Gemini with clear, structured explanations tailored to your questions."),
    ("📘", "Flashcard Maker", "Instantly transform any topic into 10 crisp Q&A flashcards for fast, interactive revision and retention."),
    ("📄", "Text Summarizer", "Condense long notes, articles, and study materials into concise key takeaways using Hugging Face's Falconsai model."),
    ("🛡️", "Safety Analysis", "Automatically evaluate conversation safety with transparent keyword checks and an interactive visual breakdown chart."),
    ("☁️", "Cloud Chat History", "Save and revisit your learning sessions anytime with secure Firebase Auth and Cloud Firestore persistence."),
    ("💬", "Feedback Loop", "Capture session feedback and reflections to continually refine and personalize your learning workflow."),
]

row1 = st.columns(3, gap="medium")
for col, (icon, title, desc) in zip(row1, features[:3]):
    with col:
        st.markdown(
            f"""
            <div class="kg-card kg-fade-up">
                <div class="kg-icon-box">{icon}</div>
                <h3 class="kg-card-title">{title}</h3>
                <p class="kg-card-desc">{desc}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

row2 = st.columns(3, gap="medium")
for col, (icon, title, desc) in zip(row2, features[3:]):
    with col:
        st.markdown(
            f"""
            <div class="kg-card kg-fade-up">
                <div class="kg-icon-box">{icon}</div>
                <h3 class="kg-card-title">{title}</h3>
                <p class="kg-card-desc">{desc}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ---------------- How It Works ----------------
st.markdown("<div style='height:2.6rem;'></div>", unsafe_allow_html=True)
st.markdown('<h2 class="kg-section-title">Start in seconds</h2>', unsafe_allow_html=True)
st.markdown(
    '<p class="kg-section-sub">Three simple steps from sign-up to a smarter study session.</p>',
    unsafe_allow_html=True,
)

steps = st.columns(3, gap="medium")
step_data = [
    ("1", "Create your account", "Sign up securely with Firebase Authentication and password-strength validation."),
    ("2", "Ask, summarize & revise", "Chat with Gemini AI, generate 10-card flashcard decks, or summarize long text."),
    ("3", "Save your knowledge", "Store named conversations in Cloud Firestore and check chat safety anytime."),
]
for col, (num, title, desc) in zip(steps, step_data):
    with col:
        st.markdown(
            f"""
            <div class="kg-step-card">
                <div class="kg-step-num">{num}</div>
                <h3 class="kg-card-title">{title}</h3>
                <p class="kg-card-desc">{desc}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

render_footer()
