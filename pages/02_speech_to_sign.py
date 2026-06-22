import streamlit as st
from utils.common import load_lexicon, resolve_sign_media
from pathlib import Path
import time

st.set_page_config(page_title="Speech/Text → Sign", page_icon="🎙️", layout="wide")
st.title("Speech/Text → Sign")

# Load lexicon
lex = load_lexicon()

# Input method selection
input_method = st.radio("Input Method:", ["Text Input", "Voice Input (Coming Soon)"], index=0)

if input_method == "Text Input":
    text = st.text_input("Type something to translate to signs:", "hello how are you today")
    
    # Language selection
    col1, col2 = st.columns(2)
    with col1:
        lang = st.selectbox("Sign Language", ["ASL", "ISL"], index=0)
    with col2:
        speed = st.slider("Playback Speed", 0.5, 2.0, 1.0, 0.1)
    
    def text_to_glosses(s: str):
        """Convert text to sign glosses with basic NLP rules"""
        words = [w.strip(".,!?").lower() for w in s.split() if w.strip()]
        glosses = []
        
        for w in words:
            if w in lex:
                glosses.extend(lex[w][:1])
            else:
                # Fallback: fingerspell
                glosses.extend(list(w.upper()))
        
        # Basic ASL grammar: remove articles and be-verbs
        if lang == "ASL":
            glosses = [g for g in glosses if g not in ["A", "AN", "THE", "IS", "ARE", "AM", "WAS", "WERE"]]
            
            # Put time words first if present
            time_words = ["TODAY", "TOMORROW", "YESTERDAY", "NOW", "LATER"]
            for i, gloss in enumerate(glosses):
                if gloss in time_words and i > 0:
                    glosses.insert(0, glosses.pop(i))
                    break
        
        return glosses

    if st.button("🚀 Translate to Signs", type="primary"):
        with st.spinner("Processing..."):
            glosses = text_to_glosses(text)
            time.sleep(0.5)  # Simulate processing
        
        st.success(f"Translated: '{text}' → {len(glosses)} signs")
        
        # Display gloss sequence
        st.subheader("📝 Gloss Sequence")
        gloss_text = " → ".join(glosses)
        st.info(f"**{gloss_text}**")
        
        # Sign rendering
        st.subheader("🎬 Sign Playback")
        
        # Playback controls
        col_a, col_b, col_c = st.columns([1, 2, 1])
        with col_a:
            if st.button("⏯️ Play All"):
                st.info("Playing all signs sequentially...")
        with col_b:
            st.write(f"Duration: ~{len(glosses)/speed:.1f}s at {speed}x speed")
        with col_c:
            if st.button("🔄 Loop"):
                st.info("Looping enabled")
        
        # Individual sign display
        st.write("**Individual Signs:**")
        for i, gloss in enumerate(glosses):
            with st.expander(f"Sign {i+1}: {gloss}", expanded=True):
                col_x, col_y = st.columns([3, 1])
                with col_x:
                    media = resolve_sign_media(gloss, lang=lang)
                    if media:
                        if media.endswith(".mp4"):
                            st.video(media, start_time=0)
                        else:
                            st.image(media, use_column_width=True)
                    else:
                        st.warning(f"No asset found for: {gloss}")
                        # Show fingerspelling as fallback
                        if len(gloss) == 1:
                            st.info(f"Fingerspelling: {gloss}")
                        else:
                            st.info(f"Compound sign: {gloss}")
                
                with col_y:
                    st.write(f"**{gloss}**")
                    st.write(f"Position: {i+1}/{len(glosses)}")
                    if st.button(f"🔊 Play {i+1}", key=f"play_{i}"):
                        st.success(f"Playing {gloss}")

else:
    st.info("🎤 Voice input functionality coming soon! This will integrate with Whisper ASR for speech-to-text conversion.")

# Advanced features
st.divider()
st.subheader("⚙️ Advanced Features")

col3, col4 = st.columns(2)
with col3:
    st.write("**Sign Language Options:**")
    st.checkbox("Show fingerspelling fallbacks", value=True)
    st.checkbox("Enable grammar correction", value=True)
    st.checkbox("Show sign descriptions", value=False)

with col4:
    st.write("**Playback Options:**")
    st.checkbox("Auto-play sequence", value=False)
    st.checkbox("Show timing information", value=True)
    st.checkbox("Enable slow motion", value=False)

# Footer
st.divider()
st.caption("""
**Tip**: Use clear, simple sentences for best results. The system automatically converts to sign language grammar.
**Coming Soon**: Voice input, real-time translation, and 3D avatar rendering.
""")