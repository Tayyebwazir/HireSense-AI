"""
IntelliHire — Settings Page
Shows configuration status and allows live Groq model switching.
"""
import streamlit as st
import config  # import the module so we can mutate config.GROQ_MODEL at runtime

from config import (
    GROQ_API_KEY, SMTP_USER, SMTP_PASSWORD,
    APP_BASE_URL, GROQ_AVAILABLE_MODELS,
)

st.set_page_config(page_title="Settings — IntelliHire", page_icon="⚙️", layout="wide")

# ── Styling ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0f0f14; }
    section[data-testid="stSidebar"] { background-color: #16161d; }
    .setting-card {
        background: #1a1a24;
        border: 1px solid #2a2a38;
        border-radius: 14px;
        padding: 22px 26px;
        margin-bottom: 18px;
    }
    h1,h2,h3,p,span,label { color: #f0f0f5 !important; }
    .ok   { color: #34d399 !important; font-weight: 600; }
    .fail { color: #f87171 !important; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

st.title("⚙️ Settings")
st.caption("Configuration status. To persist changes, also update your `.env` file.")

# ── LLM Section ─────────────────────────────────────────────────────────────
st.markdown('<div class="setting-card">', unsafe_allow_html=True)
st.subheader("🤖 Groq LLM Configuration")

col_key, col_model = st.columns([1, 2])
with col_key:
    if GROQ_API_KEY:
        st.markdown('<p class="ok">✅ API Key Configured</p>', unsafe_allow_html=True)
    else:
        st.markdown('<p class="fail">❌ GROQ_API_KEY not set</p>', unsafe_allow_html=True)
        st.caption("Get a free key at [console.groq.com](https://console.groq.com)")

with col_model:
    model_labels = [label for _, label in GROQ_AVAILABLE_MODELS]
    model_ids    = [mid   for mid, _   in GROQ_AVAILABLE_MODELS]

    # Find current model index
    current_id = config.GROQ_MODEL
    try:
        current_idx = model_ids.index(current_id)
    except ValueError:
        current_idx = 0

    chosen_label = st.selectbox(
        "Active Model (session only — update .env to persist)",
        model_labels,
        index=current_idx,
        key="model_selector",
    )
    chosen_id = model_ids[model_labels.index(chosen_label)]

    if chosen_id != config.GROQ_MODEL:
        config.GROQ_MODEL = chosen_id
        st.success(f"✅ Model switched to **{chosen_id}** for this session.")

st.markdown("""
| Family | Model ID | Best For |
|--------|----------|----------|
| Llama 3.3 | `llama-3.3-70b-versatile` | General purpose ⭐ |
| Llama 3.3 | `llama-3.3-70b-specdec` | Faster streaming output |
| Llama 3.1 | `llama-3.1-8b-instant` | Ultra-low latency |
| Llama 3.1 | `llama-3.1-70b-versatile` | Long context tasks |
| Llama 3 | `llama3-8b-8192` | Light tasks |
| Llama 3 | `llama3-70b-8192` | Complex reasoning |
| Mixtral | `mixtral-8x7b-32768` | 32K context window |
| Gemma 2 | `gemma2-9b-it` | Instruction following |
| Gemma | `gemma-7b-it` | Lightweight chats |
| DeepSeek | `deepseek-r1-distill-llama-70b` | Deep reasoning |
| Qwen | `qwen-qwq-32b` | Math / analytical |
""")
st.markdown('</div>', unsafe_allow_html=True)

# ── Email Section ────────────────────────────────────────────────────────────
st.markdown('<div class="setting-card">', unsafe_allow_html=True)
st.subheader("📧 Email (SMTP) Configuration")
col1, col2 = st.columns(2)
with col1:
    if SMTP_USER:
        st.markdown(f'<p class="ok">✅ SMTP User: {SMTP_USER}</p>', unsafe_allow_html=True)
    else:
        st.markdown('<p class="fail">❌ SMTP_USER not set</p>', unsafe_allow_html=True)
with col2:
    if SMTP_PASSWORD:
        st.markdown('<p class="ok">✅ SMTP Password configured</p>', unsafe_allow_html=True)
    else:
        st.markdown('<p class="fail">❌ SMTP_PASSWORD not set</p>', unsafe_allow_html=True)
st.caption("Use a Gmail **App Password** (not your regular password). "
           "Enable 2FA → Google Account → Security → App Passwords.")
st.markdown('</div>', unsafe_allow_html=True)

# ── App URL Section ──────────────────────────────────────────────────────────
st.markdown('<div class="setting-card">', unsafe_allow_html=True)
st.subheader("🌐 App URL & Interview Links")
st.write(f"**Base URL:** `{APP_BASE_URL}`")
sample_link = f"{APP_BASE_URL}/Interview?token=<candidate_token>"
st.write(f"**Sample interview link:** `{sample_link}`")
if "localhost" in APP_BASE_URL or "127.0.0.1" in APP_BASE_URL:
    st.warning("⚠️ You are using a **localhost** URL. Interview links sent via email will only "
               "work on this machine. Update `APP_BASE_URL` in `.env` to your public URL "
               "(e.g. from [Streamlit Cloud](https://streamlit.io/cloud) or ngrok) when deploying.")
else:
    st.success("✅ Public URL configured — interview links will work for external candidates.")
st.markdown('</div>', unsafe_allow_html=True)

# ── Footer ───────────────────────────────────────────────────────────────────
st.info("💡 Tip: Edit `.env` in the project root and **restart the app** to persist all changes.")
