import base64
import re
from pathlib import Path
import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def image_to_base64(path: Path) -> str:
    if not path.is_file():
        return ""
    return base64.b64encode(path.read_bytes()).decode("utf-8")


def inject_global_css():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

        :root {
            --kg-bg: #F6F8FC;
            --kg-surface: #FFFFFF;
            --kg-glass: rgba(255, 255, 255, 0.80);
            --kg-primary: #4F46E5;
            --kg-primary-hover: #4338CA;
            --kg-blue: #3B82F6;
            --kg-lavender: #EEF2FF;
            --kg-lavender-soft: #F5F3FF;
            --kg-border: #E2E8F0;
            --kg-text: #0F172A;
            --kg-text-muted: #475569;
            --kg-text-subtle: #64748B;
            --kg-shadow-sm: 0 2px 8px rgba(15, 23, 42, 0.04);
            --kg-shadow-md: 0 10px 30px rgba(79, 70, 229, 0.08);
            --kg-shadow-lg: 0 20px 50px rgba(15, 23, 42, 0.08);
            --kg-radius: 16px;
        }

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            color: var(--kg-text);
        }

        .stApp {
            background:
                radial-gradient(circle at 10% 10%, rgba(99, 102, 241, 0.07) 0%, transparent 42%),
                radial-gradient(circle at 90% 15%, rgba(59, 130, 246, 0.08) 0%, transparent 40%),
                radial-gradient(circle at 50% 100%, rgba(167, 139, 250, 0.06) 0%, transparent 45%),
                var(--kg-bg);
        }

        /* Headings */
        h1, h2, h3, h4 {
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
            color: var(--kg-text);
            letter-spacing: -0.02em;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background: rgba(255, 255, 255, 0.92);
            backdrop-filter: blur(16px);
            border-right: 1px solid var(--kg-border);
        }
        [data-testid="stSidebar"] .stMarkdown p {
            color: var(--kg-text-muted);
        }

        /* Buttons */
        .stButton > button,
        .stFormSubmitButton > button {
            border-radius: 12px;
            border: 1px solid var(--kg-border);
            background: #FFFFFF;
            color: var(--kg-text);
            font-weight: 600;
            padding: 0.58rem 1.15rem;
            transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1);
            box-shadow: var(--kg-shadow-sm);
        }
        .stButton > button:hover,
        .stFormSubmitButton > button:hover {
            border-color: #C7D2FE;
            background: var(--kg-lavender);
            color: var(--kg-primary);
            transform: translateY(-1px);
            box-shadow: var(--kg-shadow-md);
        }
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {
            background: linear-gradient(135deg, #4F46E5 0%, #3B82F6 100%);
            border: none;
            color: #FFFFFF !important;
            box-shadow: 0 8px 20px rgba(79, 70, 229, 0.25);
        }
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #4338CA 0%, #2563EB 100%);
            color: #FFFFFF !important;
            transform: translateY(-2px);
            box-shadow: 0 12px 26px rgba(79, 70, 229, 0.32);
        }

        /* Inputs */
        .stTextInput > div > div > input,
        .stTextArea > div > div > textarea {
            border-radius: 12px !important;
            border: 1px solid #CBD5E1 !important;
            background-color: #FFFFFF !important;
            color: var(--kg-text) !important;
            padding: 0.65rem 0.9rem !important;
            transition: border-color 0.18s ease, box-shadow 0.18s ease;
        }
        .stTextInput > div > div > input:focus,
        .stTextArea > div > div > textarea:focus {
            border-color: var(--kg-primary) !important;
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.12) !important;
        }

        /* Expander */
        [data-testid="stExpander"] {
            border: 1px solid var(--kg-border);
            border-radius: 14px;
            background: #FFFFFF;
            box-shadow: var(--kg-shadow-sm);
            overflow: hidden;
        }

        /* Chat messages */
        [data-testid="stChatMessage"] {
            background: #FFFFFF;
            border: 1px solid var(--kg-border);
            border-radius: 16px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.75rem;
            box-shadow: var(--kg-shadow-sm);
        }
        [data-testid="stChatInput"] > div {
            border-radius: 16px !important;
            border: 1px solid #CBD5E1 !important;
            background: #FFFFFF !important;
            box-shadow: var(--kg-shadow-md) !important;
        }

        /* Brand & Layout Components */
        .kg-brand {
            display: inline-flex;
            align-items: center;
            gap: 10px;
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
            font-weight: 800;
            font-size: 1.25rem;
            color: #0F172A;
            letter-spacing: -0.02em;
            text-decoration: none;
        }
        .kg-logo-badge {
            width: 38px;
            height: 38px;
            border-radius: 11px;
            background: linear-gradient(135deg, #4F46E5 0%, #3B82F6 100%);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 6px 16px rgba(79, 70, 229, 0.28);
            color: #FFFFFF;
            font-size: 1.15rem;
        }
        .kg-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 6px 14px;
            border-radius: 999px;
            background: rgba(238, 242, 255, 0.92);
            border: 1px solid #C7D2FE;
            color: #4338CA;
            font-size: 0.8rem;
            font-weight: 600;
            margin-bottom: 1.1rem;
        }
        .kg-card {
            background: rgba(255, 255, 255, 0.88);
            backdrop-filter: blur(12px);
            border: 1px solid var(--kg-border);
            border-radius: var(--kg-radius);
            padding: 1.35rem 1.4rem;
            box-shadow: var(--kg-shadow-sm);
            transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
            height: 100%;
        }
        .kg-card:hover {
            transform: translateY(-4px);
            box-shadow: var(--kg-shadow-md);
            border-color: #C7D2FE;
        }
        .kg-icon-box {
            width: 44px;
            height: 44px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.3rem;
            margin-bottom: 0.9rem;
            background: linear-gradient(135deg, #EEF2FF 0%, #EFF6FF 100%);
            border: 1px solid #E0E7FF;
        }
        .kg-card-title {
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
            font-size: 1.05rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0 0 0.35rem 0;
        }
        .kg-card-desc {
            font-size: 0.9rem;
            color: #475569;
            line-height: 1.55;
            margin: 0;
        }
        .kg-auth-card {
            background: rgba(255, 255, 255, 0.92);
            backdrop-filter: blur(18px);
            border: 1px solid rgba(203, 213, 225, 0.7);
            border-radius: 22px;
            padding: 2rem 2.1rem;
            box-shadow: var(--kg-shadow-lg);
            margin-top: 0.5rem;
        }
        .kg-auth-header {
            text-align: center;
            margin-bottom: 1.4rem;
        }
        .kg-auth-title {
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
            font-size: 1.7rem;
            font-weight: 800;
            color: #0F172A;
            margin: 0.55rem 0 0.3rem 0;
        }
        .kg-auth-subtitle {
            font-size: 0.94rem;
            color: #64748B;
            margin: 0;
        }
        .kg-footer {
            margin-top: 3rem;
            padding: 1.6rem 0 0.8rem 0;
            border-top: 1px solid var(--kg-border);
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
            color: #64748B;
            font-size: 0.85rem;
        }
        .kg-strength-track {
            height: 7px;
            border-radius: 999px;
            background: #E2E8F0;
            overflow: hidden;
            margin: 0.45rem 0 0.55rem 0;
        }
        .kg-strength-fill {
            height: 100%;
            border-radius: 999px;
            transition: width 0.25s ease, background-color 0.25s ease;
        }
        .kg-criteria-grid {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            margin-bottom: 0.65rem;
        }
        .kg-criterion {
            font-size: 0.75rem;
            font-weight: 600;
            padding: 3px 9px;
            border-radius: 999px;
            border: 1px solid #E2E8F0;
            background: #F8FAFC;
            color: #64748B;
        }
        .kg-criterion.ok {
            background: #ECFDF5;
            border-color: #A7F3D0;
            color: #047857;
        }
        /* Subtle entry animation */
        @keyframes kgFadeUp {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .kg-fade-up {
            animation: kgFadeUp 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
        }
        /* Page links */
        [data-testid="stPageLink-NavLink"] {
            border-radius: 10px;
            transition: background 0.15s ease;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_brand(subtitle: str | None = None):
    sub_html = f'<span style="font-size:0.78rem;color:#64748B;font-weight:500;display:block;margin-top:1px;">{subtitle}</span>' if subtitle else ""
    st.markdown(
        f"""
        <div class="kg-brand">
            <span class="kg-logo-badge">✦</span>
            <span>KnowledgeGPT{sub_html}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer():
    st.markdown(
        """
        <div class="kg-footer">
            <div><strong style="color:#0F172A;">KnowledgeGPT</strong> · AI-Powered Learning Workspace</div>
            <div>Built with Streamlit, Google Gemini, Firebase &amp; Hugging Face</div>
            <div>© 2026 KnowledgeGPT · Responsible AI Design</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def check_password_strength(password: str):
    checks = {
        "8+ characters": len(password) >= 8,
        "Uppercase": bool(re.search(r"[A-Z]", password)),
        "Lowercase": bool(re.search(r"[a-z]", password)),
        "Number": bool(re.search(r"\d", password)),
        "Special char": bool(re.search(r"[^A-Za-z0-9]", password)),
    }
    passed = sum(checks.values())
    if not password:
        return 0, "Enter a password", "#CBD5E1", checks
    if len(password) < 8 or passed <= 2:
        return max(1, passed), "Weak", "#DC2626", checks
    if passed == 3:
        return passed, "Fair", "#D97706", checks
    if passed == 4:
        return passed, "Good", "#2563EB", checks
    return passed, "Strong", "#059669", checks
