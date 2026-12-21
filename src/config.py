"""
src/config.py
=============
إعدادات مركزيّة — تدعم بيئتَين:
  1. التطوير المحلّيّ: تقرأ من .env عبر python-dotenv
  2. Streamlit Cloud: تقرأ من st.secrets

الـ logic: نُحاول os.getenv أوّلاً (يعمل محلّيّاً + لو كانت secrets محقونة كـ env vars).
إن فشل → نقرأ من st.secrets (Streamlit Cloud).
"""
import os
from dotenv import load_dotenv

# Load .env locally (no-op if file doesn't exist, e.g., on Streamlit Cloud)
load_dotenv()


def _get_secret(key: str, default=None):
    """
    قراءة آمنة من env vars أوّلاً، ثمّ من st.secrets.
    
    - محلّيّاً: os.getenv يجد القيمة من .env
    - على Streamlit Cloud: os.getenv قد يعمل (إن كانت secrets محقونة) أو يفشل،
      وحينها نلجأ لـ st.secrets.
    """
    # 1) جرّبي env vars أوّلاً
    value = os.getenv(key)
    if value:
        return value
    
    # 2) Fallback إلى Streamlit secrets (يعمل فقط داخل Streamlit context)
    try:
        import streamlit as st
        if hasattr(st, "secrets") and key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    
    return default


# ============================================================
# Supabase
# ============================================================
SUPABASE_URL = _get_secret("SUPABASE_URL")
SUPABASE_KEY = _get_secret("SUPABASE_KEY")

# ============================================================
# OpenAI (for embeddings + GPT comparison)
# ============================================================
OPENAI_API_KEY = _get_secret("OPENAI_API_KEY")
EMBEDDING_MODEL = "text-embedding-3-small"
OPENAI_CHAT_MODEL = "gpt-4o"

# ============================================================
# Anthropic (for generation — production model)
# ============================================================
ANTHROPIC_API_KEY = _get_secret("ANTHROPIC_API_KEY")
CLAUDE_MODEL = "claude-sonnet-5"

# ============================================================
# Google Gemini (for comparison)
# ============================================================
GEMINI_API_KEY = _get_secret("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-2.5-flash"

# ============================================================
# RAG Settings
# ============================================================
SIMILARITY_THRESHOLD = 0.3
MAX_CHUNKS = 8