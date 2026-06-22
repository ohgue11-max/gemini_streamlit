import os

import streamlit as st
from google import genai


MODEL_NAME = "gemini-2.5-flash"


st.set_page_config(page_title="Gemini Chatbot", page_icon="💬", layout="centered")

st.markdown(
    """
    <style>
      .stApp {
        background: linear-gradient(180deg, #f8fafc 0%, #eef2ff 100%);
      }
      .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 900px;
      }
      .hero {
        padding: 1.25rem 1.5rem;
        border-radius: 1.25rem;
        background: rgba(255, 255, 255, 0.72);
        border: 1px solid rgba(99, 102, 241, 0.15);
        box-shadow: 0 12px 30px rgba(15, 23, 42, 0.08);
        margin-bottom: 1rem;
      }
      .hero h1 {
        margin: 0;
        font-size: 2rem;
      }
      .hero p {
        margin: 0.5rem 0 0;
        color: #475569;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <h1>Gemini 챗봇</h1>
      <p>Streamlit + Gemini 2.5 Flash 스트리밍 채팅</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def get_api_key() -> str | None:
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        return api_key

    try:
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return None


api_key = get_api_key()

if not api_key:
    st.error("GEMINI_API_KEY가 설정되지 않았습니다. Streamlit Cloud 환경변수 또는 secrets에 추가해 주세요.")
    st.stop()

client = genai.Client(api_key=api_key)

with st.sidebar:
    st.subheader("설정")
    st.caption("모델은 고정으로 `gemini-2.5-flash`를 사용합니다.")
    if st.button("대화 초기화", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown("### 사용 팁")
    st.write("- 환경변수 `GEMINI_API_KEY` 필요")
    st.write("- Streamlit Cloud에서는 Secrets 또는 Environment Variables에 등록")


if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "안녕하세요. 무엇을 도와드릴까요?",
        }
    ]


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


def build_contents(messages: list[dict[str, str]], user_prompt: str) -> list[dict[str, str]]:
    contents = []
    for message in messages:
        if message["role"] == "assistant":
            contents.append({"role": "model", "parts": [{"text": message["content"]}]})
        elif message["role"] == "user":
            contents.append({"role": "user", "parts": [{"text": message["content"]}]})
    contents.append({"role": "user", "parts": [{"text": user_prompt}]})
    return contents


user_prompt = st.chat_input("메시지를 입력하세요")

if user_prompt:
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""

        try:
            contents = build_contents(st.session_state.messages[:-1], user_prompt)
            stream = client.models.generate_content_stream(
                model=MODEL_NAME,
                contents=contents,
            )

            for chunk in stream:
                if getattr(chunk, "text", None):
                    full_response += chunk.text
                    placeholder.markdown(full_response + "▌")

            placeholder.markdown(full_response or "_응답이 비어 있습니다._")
        except Exception as exc:
            full_response = f"오류가 발생했습니다: {exc}"
            placeholder.error(full_response)

    st.session_state.messages.append({"role": "assistant", "content": full_response})
