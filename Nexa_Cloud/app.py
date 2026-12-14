import os
import subprocess
import sys
from ddgs import DDGS
import ollama
from PIL import Image
import streamlit as st
import streamlit.components.v1 as components

# Automatically launch with `streamlit run` if started with the VS Code Play button
if "__streamlitmagic__" not in locals():
  subprocess.run([
      sys.executable,
      "-m",
      "streamlit",
      "run",
      __file__,
      "--server.address",
      "0.0.0.0",
  ])
  sys.exit()

# 1. Locate logo.png and automatically make white background transparent
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "logo.png")
TRANSPARENT_LOGO = os.path.join(BASE_DIR, "logo_transparent.png")


def prepare_logo():
  if not os.path.exists(LOGO_PATH):
    return "⚡"
  if not os.path.exists(TRANSPARENT_LOGO):
    img = Image.open(LOGO_PATH).convert("RGBA")
    pixels = img.load()
    for y in range(img.height):
      for x in range(img.width):
        r, g, b, a = pixels[x, y]
        whiteness = min(r, g, b)
        if whiteness > 240:
          pixels[x, y] = (255, 255, 255, 0)
        elif whiteness > 200:
          alpha = int(((240 - whiteness) / 40) * 255)
          pixels[x, y] = (r, g, b, alpha)
    img.save(TRANSPARENT_LOGO)
  return TRANSPARENT_LOGO


APP_ICON = prepare_logo()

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
        "background_color": "#0e1117",
        "theme_color": "#0e1117"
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

# 5. Initialize Chat History
if "messages" not in st.session_state:
  st.session_state.messages = []

# 6. Display Previous Messages
for msg in st.session_state.messages:
  avatar_icon = APP_ICON if msg["role"] == "assistant" else "🧑"
  with st.chat_message(msg["role"], avatar=avatar_icon):
    st.markdown(msg["content"])

# 7. Chat Input & Live Typing Indicator Logic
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

  system_rule = {
      "role": "system",
      "content": (
          "Your name is Nexa. You are a concise, helpful, and natural AI"
          " assistant. Keep your replies short, direct, and conversational—do"
          " not add extra paragraphs or unnecessary commentary. Your creator"
          " and owner is Shawn, but NEVER mention Shawn unless the user"
          " specifically asks who created or owns you. Use provided web search"
          " info only for factual questions."
      ),
  }

  api_messages = (
      [system_rule]
      + st.session_state.messages[:-1]
      + [{"role": "user", "content": prompt}]
  )

  with st.chat_message("assistant", avatar=APP_ICON):
    status_box = st.empty()
    message_box = st.empty()


    full_reply = ""
    stream = ollama.chat(model="llama3.2", messages=api_messages, stream=True)

    for chunk in stream:
      full_reply += chunk["message"]["content"]
      message_box.markdown(full_reply + " ▌")

    message_box.markdown(full_reply)

  st.session_state.messages.append({"role": "assistant", "content": full_reply})
