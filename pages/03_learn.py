import streamlit as st
from utils.common import load_lexicon, resolve_sign_media

st.set_page_config(page_title="Learn Signs", page_icon="📚", layout="wide")
st.title("Learn Mode")

lex = load_lexicon()
q = st.text_input("Search word or gloss")
lang = st.selectbox("Language", ["ASL","ISL"], index=0)

if st.button("Search") and q:
    word = q.lower()
    if word in lex:
        glosses = lex[word]
        for g in glosses:
            st.subheader(g)
            media = resolve_sign_media(g, lang=lang)
            if media:
                st.video(media) if media.endswith(".mp4") else st.image(media)
            else:
                st.warning("No media found. Add assets to app/assets/gifs.")
    else:
        st.info("Not in lexicon. Try another term.")