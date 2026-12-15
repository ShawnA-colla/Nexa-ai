import os
from ddgs import DDGS
from google import genai
from google.genai import types
import streamlit as st
import streamlit.components.v1 as components

# 1. Load your transparent logo directly
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TRANSPARENT_LOGO = os.path.join(BASE_DIR, "logo_transparent.png")
APP_ICON = TRANSPARENT_LOGO if os.path.exists(TRANSPARENT_LOGO) else "⚡"

# 2. Browser Tab Icon & Title
st.set_page_config(page_title="Nexa", page_icon=APP_ICON, layout="centered")

# 3. Mobile Home Screen Manifest
components.html(
    """
    <script>
      const manifest = {
        "name": "Nexa AI",
        "short_name": "Nexa",
        "start_url": window.parent.location.href,
        "display": "standalone",
        "background_color": "#090d16",
        "theme_color": "#090d16"
      };
      const blob = new Blob([JSON.stringify(manifest)], {type: 'application/json'});
      const link = document.createElement('link');
      link.rel = 'manifest';
      link.href = URL.createObjectURL(blob);
      window.parent.document.head.appendChild(link);
    </script>
    """,
    height=0,
)

# 4. Header with Custom Logo & Clear Chat Button
col1, col2, col3 = st.columns([1.2, 6, 2], vertical_alignment="center")
with col1:
  if APP_ICON != "⚡":
    st.image(APP_ICON, width=65)
  else:
    st.title("⚡")
with col2:
  st.title("Nexa")
with col3:
  if st.button("Clear Chat"):
    st.session_state.messages = []
    st.rerun()

st.caption("Personal AI Assistant")

# 5. Connect to Google AI Studio
if "GEMINI_API_KEY" not in st.secrets:
  st.error(
      "⚠️ Missing GEMINI_API_KEY in Streamlit Secrets! Add it in Manage app >"
      " Settings > Secrets."
  )
  st.stop()

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"].strip())

if "messages" not in st.session_state:
  st.session_state.messages = []

for msg in st.session_state.messages:
  avatar_icon = APP_ICON if msg["role"] == "assistant" else "🧑"
  with st.chat_message(msg["role"], avatar=avatar_icon):
    st.markdown(msg["content"])

# 6. Chat Input & Live Typing Indicator
if user_msg := st.chat_input("Ask Nexa anything..."):
  st.session_state.messages.append({"role": "user", "content": user_msg})
  with st.chat_message("user", avatar="🧑"):
    st.markdown(user_msg)

  personal_words = [
      "your name",
      "who are you",
      "created you",
      "creator",
      "made you",
      "owner",
      "shawn",
  ]
  question_starters = (
      "what",
      "who",
      "where",
      "when",
      "why",
      "how",
      "which",
      "tell me about",
      "latest",
      "news",
      "score",
      "weather",
      "price",
  )

  clean_msg = user_msg.lower().strip()
  is_personal = any(word in clean_msg for word in personal_words)
  is_fact_question = (
      clean_msg.endswith("?") or clean_msg.startswith(question_starters)
  ) and len(clean_msg.split()) > 2

  prompt = user_msg
  if is_fact_question and not is_personal:
    try:
      results = DDGS().text(user_msg, max_results=2)
      context = " ".join([r["body"] for r in results])
      prompt = (
          "Use this info ONLY if relevant to the question:"
          f" {context}\n\nQuestion: {user_msg}"
      )
    except Exception:
      pass

  chat_contents = []
  for m in st.session_state.messages[:-1]:
    role = "user" if m["role"] == "user" else "model"
    chat_contents.append(
        types.Content(role=role, parts=[types.Part.from_text(text=m["content"])])
    )
  chat_contents.append(
      types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
  )

  system_instruction = (
      "Your name is Nexa. You are a concise, helpful, and natural AI"
      " assistant. Keep your replies short, direct, and conversational—do not"
      " add extra paragraphs or unnecessary commentary. Your creator and owner"
      " is Shawn, but NEVER mention Shawn unless the user specifically asks"
      " who created or owns you. Use provided web search info only for factual"
      " questions."
  )

  with st.chat_message("assistant", avatar=APP_ICON):
    status_box = st.empty()
    message_box = st.empty()
    status_box.markdown("⏳ *Nexa is thinking...*")

    try:
      full_reply = ""
      response = client.models.generate_content_stream(
          model="gemini-3.5-flash-lite",
          contents=chat_contents,
          config=types.GenerateContentConfig(
              system_instruction=system_instruction
          ),
      )

      for chunk in response:
        if chunk.text:
          status_box.markdown("✍️ *Nexa is typing...*")
          full_reply += chunk.text
          message_box.markdown(full_reply + " ▌")

      message_box.markdown(full_reply)
      status_box.caption("✅ Finished")
      st.session_state.messages.append(
          {"role": "assistant", "content": full_reply}
      )
    except Exception as e:
      status_box.empty()
      st.error(f"Exact Error: {e}")
