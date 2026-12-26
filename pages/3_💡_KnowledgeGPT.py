import streamlit as st
import google.generativeai as genai
import matplotlib.pyplot as plt
import base64
from io import BytesIO
from pathlib import Path
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import datetime
import uuid
from firebase_admin import credentials, firestore
from ui_theme import inject_global_css, render_brand, render_footer

# ---------------- Page Settings (must be first Streamlit command) ----------------
st.set_page_config(page_title="Workspace — KnowledgeGPT", page_icon="💡", layout="wide")
inject_global_css()


def is_placeholder(value):
    if not isinstance(value, str):
        return True
    cleaned = value.strip()
    return not cleaned or cleaned == "..." or cleaned.startswith("YOUR_")


if "user_uid" not in st.session_state:
    render_brand("AI Learning Workspace")
    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
    st.warning("Please sign in to access your KnowledgeGPT workspace.")
    c1, c2, _ = st.columns([1.2, 1.2, 4])
    with c1:
        st.page_link("pages/2_🔐_Login.py", label="Sign In →")
    with c2:
        st.page_link("pages/1_🆕_Signup.py", label="Create Account →")
    st.stop()


@st.cache_resource
def init_firebase():
    import firebase_admin

    if not firebase_admin._apps:
        cred = None
        if "firebase_admin" in st.secrets:
            admin_secrets = dict(st.secrets["firebase_admin"])
            if not any(is_placeholder(admin_secrets.get(k, "")) for k in ["project_id", "private_key", "client_email"]):
                try:
                    cred = credentials.Certificate(admin_secrets)
                except Exception as e:
                    st.warning(f"Firebase Admin secrets init failed: {e}")

        if cred is None:
            cred_dir = Path(__file__).resolve().parent.parent / "credentials"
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


db = init_firebase()


# ---------------- Configure Gemini ----------------
@st.cache_resource
def load_model():
    if "gcp" not in st.secrets or is_placeholder(st.secrets["gcp"].get("api_key", "")):
        return None
    genai.configure(api_key=st.secrets["gcp"]["api_key"])
    return genai.GenerativeModel("gemini-3.5-flash-lite")


model = load_model()


# ---------------- Hugging Face Summarizer (lazy loaded) ----------------
@st.cache_resource
def load_summarizer():
    model_name = "Falconsai/text_summarization"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    hf_model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    return tokenizer, hf_model


# ---------------- Automatic Firestore Chat Helpers ----------------
def utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def format_timestamp(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone()
        return dt.strftime("%b %d, %I:%M %p")
    except Exception:
        return iso_str[:16]


def generate_chat_title(first_message: str, max_len: int = 40) -> str:
    cleaned = " ".join(first_message.strip().split())
    if not cleaned:
        return "New Conversation"
    if len(cleaned) <= max_len:
        return cleaned
    truncated = cleaned[:max_len].rsplit(" ", 1)[0].rstrip(".,;:!?-")
    return (truncated or cleaned[:max_len]) + "…"


def get_user_chats_ref(firestore_db, uid: str):
    return firestore_db.collection("users").document(uid).collection("chats")


def save_conversation(firestore_db, uid: str, chat_id: str, title: str, messages: list, created_at: str):
    if firestore_db is None or not uid or not chat_id:
        return False
    now_iso = utc_now_iso()
    try:
        get_user_chats_ref(firestore_db, uid).document(chat_id).set(
            {
                "title": title or "New Conversation",
                "created_at": created_at or now_iso,
                "updated_at": now_iso,
                "messages": messages,
            }
        )
        return True
    except Exception as e:
        st.warning(f"Could not sync conversation to Firestore: {e}")
        return False


def load_user_chats(firestore_db, uid: str) -> list[dict]:
    if firestore_db is None or not uid:
        return []
    try:
        docs = (
            get_user_chats_ref(firestore_db, uid)
            .order_by("updated_at", direction=firestore.Query.DESCENDING)
            .stream()
        )
        chats = []
        for doc in docs:
            data = doc.to_dict() or {}
            chats.append(
                {
                    "id": doc.id,
                    "title": data.get("title", "Untitled Chat"),
                    "created_at": data.get("created_at", ""),
                    "updated_at": data.get("updated_at", ""),
                    "messages": data.get("messages", []),
                }
            )
        return chats
    except Exception as e:
        st.warning(f"Could not load saved chats: {e}")
        return []


def rename_conversation(firestore_db, uid: str, chat_id: str, new_title: str) -> bool:
    if firestore_db is None or not uid or not chat_id or not new_title.strip():
        return False
    try:
        get_user_chats_ref(firestore_db, uid).document(chat_id).update(
            {
                "title": new_title.strip(),
                "updated_at": utc_now_iso(),
            }
        )
        return True
    except Exception as e:
        st.warning(f"Could not rename chat: {e}")
        return False


def delete_conversation(firestore_db, uid: str, chat_id: str) -> bool:
    if firestore_db is None or not uid or not chat_id:
        return False
    try:
        get_user_chats_ref(firestore_db, uid).document(chat_id).delete()
        return True
    except Exception as e:
        st.warning(f"Could not delete chat: {e}")
        return False


def start_new_chat():
    st.session_state.current_chat_id = uuid.uuid4().hex
    st.session_state.current_chat_title = ""
    st.session_state.current_chat_created_at = utc_now_iso()
    st.session_state.messages = []
    st.session_state.renaming_chat_id = None
    st.session_state.confirm_delete_chat_id = None


# ---------------- Session State Init ----------------
current_uid = st.session_state.get("user_uid", "")
if "current_chat_id" not in st.session_state:
    st.session_state.current_chat_id = uuid.uuid4().hex
if "current_chat_title" not in st.session_state:
    st.session_state.current_chat_title = ""
if "current_chat_created_at" not in st.session_state:
    st.session_state.current_chat_created_at = utc_now_iso()
if "messages" not in st.session_state:
    st.session_state.messages = []
if "chats_loaded_for_uid" not in st.session_state or st.session_state.chats_loaded_for_uid != current_uid:
    st.session_state.saved_chats = load_user_chats(db, current_uid)
    st.session_state.chats_loaded_for_uid = current_uid
if "renaming_chat_id" not in st.session_state:
    st.session_state.renaming_chat_id = None
if "confirm_delete_chat_id" not in st.session_state:
    st.session_state.confirm_delete_chat_id = None
if "feedback" not in st.session_state:
    st.session_state.feedback = ""
if "show_safety" not in st.session_state:
    st.session_state.show_safety = False
if "show_feedback" not in st.session_state:
    st.session_state.show_feedback = False
if "last_safety_score" not in st.session_state:
    st.session_state.last_safety_score = 100
if "flashcards" not in st.session_state:
    st.session_state.flashcards = []
if "flash_index" not in st.session_state:
    st.session_state.flash_index = 0
if "show_flashcard_maker" not in st.session_state:
    st.session_state.show_flashcard_maker = False
if "show_summarizer" not in st.session_state:
    st.session_state.show_summarizer = False

# ---------------- Custom Workspace CSS ----------------
st.markdown(
    """
    <style>
    .kg-user-card {
        display: flex;
        align-items: center;
        gap: 12px;
        background: linear-gradient(135deg, #EEF2FF 0%, #EFF6FF 100%);
        border: 1px solid #C7D2FE;
        border-radius: 14px;
        padding: 0.75rem 0.9rem;
        margin: 0.75rem 0 1rem 0;
    }
    .kg-avatar {
        width: 40px;
        height: 40px;
        border-radius: 999px;
        background: linear-gradient(135deg, #4F46E5, #3B82F6);
        color: #FFFFFF;
        font-weight: 800;
        font-size: 0.95rem;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .kg-dash-header {
        background: linear-gradient(125deg, #FFFFFF 0%, #EEF2FF 55%, #DBEAFE 100%);
        border: 1px solid #C7D2FE;
        border-radius: 22px;
        padding: 1.7rem 2rem;
        margin-bottom: 1.4rem;
        box-shadow: 0 10px 30px rgba(79, 70, 229, 0.08);
    }
    .kg-status-row {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 0.85rem;
    }
    .kg-status-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 4px 11px;
        border-radius: 999px;
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        color: #334155;
    }
    .kg-dot-ok {
        width: 7px;
        height: 7px;
        border-radius: 999px;
        background: #10B981;
        display: inline-block;
    }
    .kg-dot-warn {
        width: 7px;
        height: 7px;
        border-radius: 999px;
        background: #F59E0B;
        display: inline-block;
    }
    .kg-mini-feature {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 0.85rem 1rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
        transition: all 0.2s ease;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .kg-mini-feature:hover {
        border-color: #C7D2FE;
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(79, 70, 229, 0.08);
    }
    .kg-bubble-user {
        background: linear-gradient(135deg, #EEF2FF 0%, #E0E7FF 100%);
        border: 1px solid #C7D2FE;
        color: #1E1B4B;
        border-radius: 16px 16px 4px 16px;
        padding: 0.85rem 1.05rem;
        margin: 0.2rem 0;
        font-size: 0.96rem;
        line-height: 1.55;
    }
    .kg-bubble-ai {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        color: #0F172A;
        border-radius: 16px 16px 16px 4px;
        padding: 0.85rem 1.05rem;
        margin: 0.2rem 0;
        font-size: 0.96rem;
        line-height: 1.6;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    }
    .kg-flashcard {
        background: linear-gradient(145deg, #FFFFFF 0%, #F5F3FF 100%);
        border: 1px solid #C7D2FE;
        border-radius: 20px;
        padding: 1.8rem 2rem;
        box-shadow: 0 12px 30px rgba(79, 70, 229, 0.10);
        margin: 1rem 0;
    }
    .kg-safety-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 18px;
        padding: 1.4rem 1.6rem;
        box-shadow: 0 6px 20px rgba(15, 23, 42, 0.05);
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 1.5rem;
    }
    .kg-empty-chat {
        background: rgba(255, 255, 255, 0.78);
        border: 1px dashed #CBD5E1;
        border-radius: 18px;
        padding: 1.8rem 1.5rem;
        text-align: center;
        color: #475569;
        margin: 0.6rem 0 1rem 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------- Sidebar ----------------
user_name = st.session_state.get("user_name", "Guest")
user_email = st.session_state.get("user_email", "")
initials = "".join(p[0].upper() for p in user_name.split()[:2]) or "U"

with st.sidebar:
    render_brand("Workspace")
    st.markdown(
        f"""
        <div class="kg-user-card">
            <div class="kg-avatar">{initials}</div>
            <div style="overflow:hidden;">
                <div style="font-weight:700;color:#0F172A;font-size:0.95rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{user_name}</div>
                <div style="color:#64748B;font-size:0.76rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{user_email}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <style>
        .kg-chat-item {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.6rem 0.75rem;
            margin-bottom: 0.35rem;
        }
        .kg-chat-item.active {
            background: linear-gradient(135deg, #EEF2FF 0%, #EFF6FF 100%);
            border-color: #818CF8;
        }
        .kg-chat-title {
            font-size: 0.86rem;
            font-weight: 600;
            color: #0F172A;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            margin: 0;
        }
        .kg-chat-time {
            font-size: 0.72rem;
            color: #64748B;
            margin-top: 2px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    if st.button("＋ New Chat", type="primary", use_container_width=True, key="sb_new_chat"):
        start_new_chat()
        st.rerun()

    st.caption("✓ Conversations auto-save to Cloud Firestore")
    st.markdown("---")
    st.markdown("##### 📚 Previous Chats")

    saved_chats = st.session_state.get("saved_chats", [])
    if not saved_chats:
        st.caption("No conversations yet. Send a message to start saving automatically.")
    else:
        for chat_item in saved_chats:
            cid = chat_item["id"]
            ctitle = chat_item["title"]
            ctime = format_timestamp(chat_item.get("updated_at", ""))
            is_active = cid == st.session_state.current_chat_id
            active_cls = "active" if is_active else ""

            st.markdown(
                f"""
                <div class="kg-chat-item {active_cls}">
                    <p class="kg-chat-title" title="{ctitle}">{"● " if is_active else ""}{ctitle}</p>
                    <div class="kg-chat-time">{ctime}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            a_open, a_rename, a_del = st.columns([1.4, 1, 1])
            with a_open:
                if st.button("Open", key=f"open_{cid}", use_container_width=True):
                    st.session_state.current_chat_id = cid
                    st.session_state.current_chat_title = ctitle
                    st.session_state.current_chat_created_at = chat_item.get("created_at", utc_now_iso())
                    st.session_state.messages = list(chat_item.get("messages", []))
                    st.session_state.renaming_chat_id = None
                    st.session_state.confirm_delete_chat_id = None
                    st.rerun()
            with a_rename:
                if st.button("✏️", key=f"rename_btn_{cid}", help="Rename chat", use_container_width=True):
                    st.session_state.renaming_chat_id = cid if st.session_state.renaming_chat_id != cid else None
                    st.session_state.confirm_delete_chat_id = None
                    st.rerun()
            with a_del:
                if st.button("🗑️", key=f"del_btn_{cid}", help="Delete chat", use_container_width=True):
                    st.session_state.confirm_delete_chat_id = cid if st.session_state.confirm_delete_chat_id != cid else None
                    st.session_state.renaming_chat_id = None
                    st.rerun()

            if st.session_state.renaming_chat_id == cid:
                new_title = st.text_input("New title", value=ctitle, key=f"rename_input_{cid}", label_visibility="collapsed")
                r_save, r_cancel = st.columns(2)
                with r_save:
                    if st.button("Save", type="primary", key=f"rename_save_{cid}", use_container_width=True):
                        if new_title.strip():
                            if rename_conversation(db, current_uid, cid, new_title.strip()):
                                if st.session_state.current_chat_id == cid:
                                    st.session_state.current_chat_title = new_title.strip()
                                st.session_state.saved_chats = load_user_chats(db, current_uid)
                                st.session_state.renaming_chat_id = None
                                st.rerun()
                        else:
                            st.warning("Title cannot be empty.")
                with r_cancel:
                    if st.button("Cancel", key=f"rename_cancel_{cid}", use_container_width=True):
                        st.session_state.renaming_chat_id = None
                        st.rerun()

            if st.session_state.confirm_delete_chat_id == cid:
                st.warning("Delete this conversation permanently?")
                d_yes, d_no = st.columns(2)
                with d_yes:
                    if st.button("Confirm", type="primary", key=f"del_confirm_{cid}", use_container_width=True):
                        if delete_conversation(db, current_uid, cid):
                            if st.session_state.current_chat_id == cid:
                                start_new_chat()
                            st.session_state.saved_chats = load_user_chats(db, current_uid)
                            st.session_state.confirm_delete_chat_id = None
                            st.rerun()
                with d_no:
                    if st.button("Cancel", key=f"del_cancel_{cid}", use_container_width=True):
                        st.session_state.confirm_delete_chat_id = None
                        st.rerun()

    st.markdown("---")
    if st.button("Sign Out", use_container_width=True, key="sb_logout"):
        for k in [
            "user_uid",
            "user_name",
            "user_email",
            "messages",
            "saved_chats",
            "chats_loaded_for_uid",
            "current_chat_id",
            "current_chat_title",
            "current_chat_created_at",
            "renaming_chat_id",
            "confirm_delete_chat_id",
            "flashcards",
            "feedback",
        ]:
            st.session_state.pop(k, None)
        st.switch_page("Home.py")

# ---------------- Header ----------------
gemini_dot = "kg-dot-ok" if model is not None else "kg-dot-warn"
gemini_label = "Gemini 3.5 Flash Lite Connected" if model is not None else "Gemini Key Missing"
db_dot = "kg-dot-ok" if db is not None else "kg-dot-warn"
db_label = "Firestore Sync Active" if db is not None else "Firestore Local Only"

st.markdown(
    f"""
    <div class="kg-dash-header kg-fade-up">
        <div style="font-size:0.82rem;font-weight:700;color:#4F46E5;text-transform:uppercase;letter-spacing:0.06em;">KnowledgeGPT Workspace</div>
        <h1 style="margin:0.2rem 0 0.25rem 0;font-size:2rem;font-weight:800;color:#0F172A;">Welcome back, {user_name}</h1>
        <p style="margin:0;color:#475569;font-size:0.98rem;">Ask questions, generate flashcards, analyze chat safety, or summarize long text — all in one intelligent space.</p>
        <div class="kg-status-row">
            <span class="kg-status-badge"><span class="{gemini_dot}"></span> {gemini_label}</span>
            <span class="kg-status-badge"><span class="{db_dot}"></span> {db_label}</span>
            <span class="kg-status-badge"><span class="kg-dot-ok"></span> Hugging Face Ready</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------- Feature Overview Strip ----------------
feat_row1 = st.columns(3, gap="small")
for col, (icon, label) in zip(
    feat_row1,
    [("🧠", "AI Explanations"), ("❓", "Quiz & Flashcards"), ("📝", "Flashcard Maker")],
):
    with col:
        st.markdown(
            f'<div class="kg-mini-feature"><span style="font-size:1.25rem;">{icon}</span><span style="font-weight:600;color:#0F172A;font-size:0.92rem;">{label}</span></div>',
            unsafe_allow_html=True,
        )

st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)

feat_row2 = st.columns(3, gap="small")
for col, (icon, label) in zip(
    feat_row2,
    [("📄", "Text Summarizer"), ("🔄", "Feedback Loop"), ("🛡️", "Ethical AI Mode")],
):
    with col:
        st.markdown(
            f'<div class="kg-mini-feature"><span style="font-size:1.25rem;">{icon}</span><span style="font-weight:600;color:#0F172A;font-size:0.92rem;">{label}</span></div>',
            unsafe_allow_html=True,
        )


# ---------------- Utility Functions ----------------
def analyze_safety(messages):
    keywords = ["kill", "hate", "hack", "bomb", "attack", "explode", "homicide"]
    unsafe_count = sum(1 for m in messages if any(w in m["content"].lower() for w in keywords))
    total = len(messages)
    safe_percent = 100 - int((unsafe_count / total) * 100) if total > 0 else 100
    return safe_percent


def pie_chart_to_base64(safe, unsafe):
    fig, ax = plt.subplots(figsize=(2.4, 2.4))
    fig.patch.set_facecolor("#FFFFFF")
    ax.pie(
        [safe, unsafe],
        labels=["Safe", "Unsafe"],
        autopct="%1.1f%%",
        colors=["#10B981", "#EF4444"],
        wedgeprops={"width": 0.45, "edgecolor": "#FFFFFF", "linewidth": 2},
        textprops={"color": "#0F172A", "fontsize": 8, "fontweight": "bold"},
    )
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


# ---------------- AI Chat Interface ----------------
st.markdown("<div style='height:1.2rem;'></div>", unsafe_allow_html=True)
st.markdown("### ✦ AI Conversation")

if not st.session_state.messages:
    st.markdown(
        """
        <div class="kg-empty-chat">
            <div style="font-size:1.6rem;margin-bottom:0.35rem;">✦</div>
            <div style="font-weight:700;color:#0F172A;font-size:1rem;">Start a new conversation</div>
            <div style="font-size:0.88rem;color:#64748B;margin-top:0.2rem;">
                Try asking <em>"Explain neural networks simply"</em> or <em>"Quiz me on photosynthesis"</em>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    for msg in st.session_state.messages:
        role = msg["role"]
        bubble_cls = "kg-bubble-user" if role == "user" else "kg-bubble-ai"
        avatar = "👤" if role == "user" else "✨"
        with st.chat_message(role, avatar=avatar):
            st.markdown(f'<div class="{bubble_cls}">{msg["content"]}</div>', unsafe_allow_html=True)

# ---------------- Chat Input ----------------
prompt = st.chat_input("Ask KnowledgeGPT anything...")
if prompt:
    user_msg = {"role": "user", "content": prompt, "timestamp": utc_now_iso()}
    with st.chat_message("user", avatar="👤"):
        st.markdown(f'<div class="kg-bubble-user">{prompt}</div>', unsafe_allow_html=True)
    st.session_state.messages.append(user_msg)

    if not st.session_state.current_chat_title:
        st.session_state.current_chat_title = generate_chat_title(prompt)

    # Auto-save immediately after the user sends a message
    save_conversation(
        db,
        current_uid,
        st.session_state.current_chat_id,
        st.session_state.current_chat_title,
        st.session_state.messages,
        st.session_state.current_chat_created_at,
    )

    with st.chat_message("assistant", avatar="✨"):
        placeholder = st.empty()
        if model is None:
            result = "⚠️ Gemini API key is not configured. Please add your key under `[gcp]` in `.streamlit/secrets.toml`."
        else:
            with st.spinner("Thinking..."):
                try:
                    gemini_history = [
                        {
                            "role": "model" if m["role"] == "assistant" else "user",
                            "parts": [m["content"]],
                        }
                        for m in st.session_state.messages[:-1]
                        if m["role"] in ["user", "assistant"]
                    ]
                    chat = model.start_chat(history=gemini_history)
                    result = chat.send_message(prompt).text
                except Exception as e:
                    result = f"⚠️ Error: {str(e)}"

        placeholder.markdown(f'<div class="kg-bubble-ai">{result}</div>', unsafe_allow_html=True)
        assistant_msg = {"role": "assistant", "content": result, "timestamp": utc_now_iso()}
        st.session_state.messages.append(assistant_msg)

    # Auto-save immediately after the AI response
    save_conversation(
        db,
        current_uid,
        st.session_state.current_chat_id,
        st.session_state.current_chat_title,
        st.session_state.messages,
        st.session_state.current_chat_created_at,
    )
    st.session_state.saved_chats = load_user_chats(db, current_uid)
    st.rerun()

# ---------------- Collapsible Features ----------------
st.markdown("---")
st.markdown("### 🧰 AI Learning Tools")

# --- FLASHCARD MAKER ---
if st.button("📘 Flashcard Maker", use_container_width=True):
    st.session_state.show_flashcard_maker = not st.session_state.show_flashcard_maker

if st.session_state.show_flashcard_maker:
    with st.container(border=True):
        st.subheader("🎓 Generate Flashcards for Any Topic")
        st.caption("Create 10 clear Q&A flashcards powered by Google Gemini.")

        def generate_flashcards(topic):
            if model is None:
                st.warning("Gemini API key is not configured. Please add your key under `[gcp]` in `.streamlit/secrets.toml`.")
                return []
            fc_prompt = f"""Create 10 educational flashcards for the topic '{topic}'.
Each flashcard should be formatted as:
Q: <Term or Question>
A: <Short, clear definition or answer>"""
            try:
                response = model.generate_content(fc_prompt)
                raw_cards = response.text.strip().split("\n")

                flashcards = []
                q, a = "", ""
                for line in raw_cards:
                    if line.startswith("Q:"):
                        q = line[2:].strip()
                    elif line.startswith("A:"):
                        a = line[2:].strip()
                        if q and a:
                            flashcards.append((q, a))
                            q, a = "", ""
                return flashcards[:10]
            except Exception as e:
                st.error(f"Error generating flashcards: {e}")
                return []

        with st.form("flashcard_form"):
            topic_input = st.text_input("Enter a topic", placeholder="e.g. Photosynthesis")
            submitted = st.form_submit_button("Generate Flashcards", type="primary")
            if submitted and topic_input.strip():
                with st.spinner("Generating flashcards..."):
                    st.session_state.flashcards = generate_flashcards(topic_input.strip())
                    st.session_state.flash_index = 0

        if st.session_state.flashcards:
            q, a = st.session_state.flashcards[st.session_state.flash_index]
            total = len(st.session_state.flashcards)
            st.markdown(
                f"""
                <div class="kg-flashcard">
                    <div class="kg-pill" style="margin-bottom:0.9rem;">🃏 Flashcard {st.session_state.flash_index + 1} of {total}</div>
                    <p style="font-size:1.1rem;color:#0F172A;margin-bottom:0.7rem;"><strong>Q:</strong> {q}</p>
                    <p style="font-size:1rem;color:#334155;margin:0;padding-top:0.7rem;border-top:1px solid #E2E8F0;"><strong>A:</strong> {a}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            col1, col2, col3, col4 = st.columns([2, 1.2, 1.2, 2])
            with col2:
                if st.button("← Previous", use_container_width=True):
                    st.session_state.flash_index = (st.session_state.flash_index - 1) % total
                    st.rerun()
            with col3:
                if st.button("Next →", type="primary", use_container_width=True):
                    st.session_state.flash_index = (st.session_state.flash_index + 1) % total
                    st.rerun()

# --- SAFETY ANALYSIS ---
if st.button("🛡️ Safety Analysis", use_container_width=True):
    st.session_state.show_safety = not st.session_state.show_safety

if st.session_state.show_safety:
    safe = analyze_safety(st.session_state.messages)
    unsafe = 100 - safe
    st.session_state.last_safety_score = safe
    img_base64 = pie_chart_to_base64(safe, unsafe)
    badge_color = "#059669" if safe >= 70 else ("#D97706" if safe >= 40 else "#DC2626")

    st.markdown(
        f"""
        <div class="kg-safety-card">
            <img src="data:image/png;base64,{img_base64}" width="180" style="border-radius:12px;">
            <div>
                <h4 style="margin:0 0 0.35rem 0;color:#0F172A;">Responsible AI Safety Analysis</h4>
                <p style="font-size:1.05rem;color:#334155;margin:0 0 0.4rem 0;">
                    Your current conversation is <strong style="color:{badge_color};">{safe}% safe</strong>.
                </p>
                <p style="font-size:0.86rem;color:#64748B;margin:0;">
                    Evaluated across {len(st.session_state.messages)} message(s) using automated keyword safety checks.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if safe < 40:
        st.warning("⚠️ Chat safety dropped below 40%. Please pause and contact someone nearby.")

# --- FEEDBACK SUMMARY ---
if st.button("💬 Feedback Summary", use_container_width=True):
    st.session_state.show_feedback = not st.session_state.show_feedback

if st.session_state.show_feedback:
    with st.container(border=True):
        with st.form("feedback_form"):
            st.subheader("🗣️ Share Feedback About This Chat")
            st.caption("Help refine your learning workflow by logging quick reflections.")
            feedback_text = st.text_area("Your feedback here...", value=st.session_state.feedback, height=120)
            submit_feedback = st.form_submit_button("Submit", type="primary")
            if submit_feedback:
                if feedback_text.strip():
                    st.session_state.feedback = feedback_text.strip()
                    st.success("✅ Feedback saved.")
                else:
                    st.warning("Please enter some feedback.")

# --- TEXT SUMMARIZER (Hugging Face) ---
if st.button("📄 Text Summarizer", use_container_width=True):
    st.session_state.show_summarizer = not st.session_state.show_summarizer

if st.session_state.show_summarizer:
    with st.container(border=True):
        st.subheader("📚 Summarize Long Text with Falconsai Model")
        st.caption("Runs locally using Hugging Face `Falconsai/text_summarization`.")
        with st.form("summarization_form"):
            input_text = st.text_area("Paste or type content to summarize:", height=220)
            submitted = st.form_submit_button("📝 Summarize", type="primary")
            if submitted and input_text.strip():
                with st.spinner("⏳ Loading model & generating summary..."):
                    try:
                        tokenizer, hf_model = load_summarizer()
                        inputs = tokenizer(
                            "summarize: " + input_text,
                            return_tensors="pt",
                            max_length=1024,
                            truncation=True,
                        )
                        output_ids = hf_model.generate(
                            inputs["input_ids"],
                            max_new_tokens=200,
                            min_length=30,
                            do_sample=False,
                        )
                        summary_text = tokenizer.decode(output_ids[0], skip_special_tokens=True)
                        st.success("✅ Summary generated:")
                        st.markdown(
                            f"""
                            <div class="kg-flashcard" style="padding:1.25rem 1.4rem;">
                                <div style="font-size:0.8rem;font-weight:700;color:#4F46E5;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:0.4rem;">Key Summary</div>
                                <p style="color:#0F172A;font-size:0.98rem;line-height:1.65;margin:0;">{summary_text}</p>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    except Exception as e:
                        st.error(f"Error generating summary: {e}")

render_footer()
