# KnowledgeGPT

**Your Knowledge. Your AI. One Intelligent Space.**

KnowledgeGPT is a modern, light-themed AI SaaS learning workspace built with **Streamlit**, **Google Gemini**, **Firebase**, and **Hugging Face**. It combines multi-turn AI conversations, interactive flashcards, local text summarization, responsible AI safety analysis, and cloud-synced chat history in one clean interface.

- **Live Demo:** [https://knowledgegpt49.streamlit.app/](https://knowledgegpt49.streamlit.app/)
- **GitHub Repository:** https://github.com/gandhamsriram/KnowledgeGPT

---

## Key Features

- **Modern SaaS Landing Page** — Soft blue, lavender, and white glassmorphic design with custom AI hero artwork and clear onboarding CTAs.
- **Secure Authentication** — Firebase Email/Password **Sign Up** (with minimum 8-character validation, live strength indicator, criteria pills, show/hide toggle, and confirm-password check) and **Sign In** (with show/hide toggle and **Forgot Password** email reset).
- **Multi-Turn AI Chat** — Conversational learning assistant powered by **Google Gemini (`gemini-3.5-flash-lite`)** with modern styled chat bubbles and loading states.
- **Flashcard Maker** — Generates 10 structured Q&A flashcards for any topic with interactive Previous/Next navigation.
- **Text Summarizer** — Condenses long notes and articles locally using Hugging Face `Falconsai/text_summarization` (`AutoTokenizer` + `AutoModelForSeq2SeqLM`).
- **Safety Analysis** — Evaluates chat safety with transparent keyword checks and an interactive donut chart (`matplotlib`).
- **Feedback Summary** — Captures user reflections and session feedback cleanly.
- **Cloud Chat History** — Saves named conversations to **Cloud Firestore** with user profiles stored in **Firebase Realtime Database**.

---

## Tech Stack

| Component | Technology |
|---|---|
| Frontend / UI | Streamlit (custom light-theme SaaS design system) |
| AI Chat & Flashcards | Google Gemini API (`gemini-3.5-flash-lite`) |
| Text Summarization | Hugging Face Transformers (`Falconsai/text_summarization`, PyTorch CPU) |
| Authentication | Firebase Authentication (`pyrebase4`) |
| User Profiles | Firebase Realtime Database |
| Chat History | Cloud Firestore (`firebase-admin`) |
| Visualization | Matplotlib |

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/gandhamsriram/KnowledgeGPT.git
cd KnowledgeGPT
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

*(Recommended on Windows/CPU-only machines to keep PyTorch lightweight:)*

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

### 3. Configure environment & secrets

Create `.streamlit/secrets.toml` locally (this file is excluded by `.gitignore` — **never commit secrets**):

```toml
[firebase]
apiKey = "YOUR_FIREBASE_WEB_API_KEY"
authDomain = "YOUR_PROJECT.firebaseapp.com"
databaseURL = "https://YOUR_PROJECT-default-rtdb.region.firebasedatabase.app"
projectId = "YOUR_PROJECT_ID"
storageBucket = "YOUR_PROJECT.firebasestorage.app"
messagingSenderId = "YOUR_SENDER_ID"
appId = "YOUR_APP_ID"
measurementId = "YOUR_MEASUREMENT_ID"

[gcp]
api_key = "YOUR_GEMINI_API_KEY"

[firebase_admin]
type = "service_account"
project_id = "YOUR_PROJECT_ID"
private_key_id = "YOUR_PRIVATE_KEY_ID"
private_key = "YOUR_PRIVATE_KEY"
client_email = "YOUR_CLIENT_EMAIL"
client_id = "YOUR_CLIENT_ID"
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "YOUR_CLIENT_X509_CERT_URL"
```

Alternatively, place your Firebase Admin SDK service-account JSON inside a local `credentials/` folder (also ignored by `.gitignore`).

### 4. Firebase Realtime Database Rules

In **Firebase Console → Realtime Database → Rules**, publish user-scoped rules:

```json
{
  "rules": {
    "users": {
      "$uid": {
        ".read": "auth != null && auth.uid == $uid",
        ".write": "auth != null && auth.uid == $uid"
      }
    }
  }
}
```

### 5. Run locally

```bash
streamlit run Home.py
```

Open `http://localhost:8501` in your browser.

---

## Project Structure

```text
KnowledgeGPT/
├── Home.py                       # Landing page
├── ui_theme.py                   # Shared SaaS design system & validation helpers
├── assets/
│   └── hero_bg.png               # AI SaaS hero background artwork
├── pages/
│   ├── 1_🆕_Signup.py            # Signup with live password validation
│   ├── 2_🔐_Login.py             # Login with forgot password reset
│   └── 3_💡_KnowledgeGPT.py      # Dashboard, Gemini chat & AI tools
├── .streamlit/
│   └── config.toml               # Light theme & server configuration
├── requirements.txt              # Python 3.12-compatible dependencies
└── .gitignore                    # Excludes secrets, .env, credentials/
```

---

## Security

- `.streamlit/secrets.toml`, `.streamlit/.env`, `.env`, and `credentials/` are excluded in `.gitignore`.
- No API keys or service-account credentials are hardcoded in source files.
- Realtime Database reads and writes use the authenticated user's Firebase `idToken`.

---

## License

This project is licensed under the MIT License.
