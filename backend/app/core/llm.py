
from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import GOOGLE_API_KEY, GEMINI_MODEL


def get_llm():
    if not GOOGLE_API_KEY:
        raise ValueError("GOOGLE_API_KEY belum dikonfigurasi.")

    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        google_api_key=GOOGLE_API_KEY,
    )

# Fungsi get_llm() nantinya akan digunakan oleh AI Agent untuk mengakses model Gemini.