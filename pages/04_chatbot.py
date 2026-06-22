import streamlit as st
from utils.common import resolve_sign_media

st.set_page_config(page_title="Voice Chatbot", page_icon="🤖", layout="wide")
st.title("Chatbot (placeholder)")

prompt = st.text_input("You:")
if st.button("Send") and prompt:
    # Placeholder: echo bot
    response = f"I heard: {prompt}"
    st.write("Bot:", response)
    # Render a canned sign (HELLO) as demo
    media = resolve_sign_media("HELLO", lang="ASL")
    if media:
        st.write("Sign rendering of a keyword: HELLO")
        st.video(media) if media.endswith(".mp4") else st.image(media)