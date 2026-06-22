import streamlit as st
import cv2
import numpy as np
import time
import sys
from pathlib import Path
from PIL import Image
import base64

# Add app directory to path
try:
    app_dir = Path(__file__).parent.parent
except NameError:
    app_dir = Path.cwd()
sys.path.append(str(app_dir))

from core.sign_recognition import MediaPipeSignRecognizer
from services.database_service import DatabaseService

st.set_page_config(page_title="Text → Sign", page_icon="🎙️", layout="wide")

# Clean, Notion-like CSS
st.markdown("""
<style>
    .main-header {
        background: #ffffff;
        padding: 2rem;
        border-radius: 8px;
        color: #37352f;
        text-align: center;
        margin-bottom: 2rem;
        border: 1px solid #e9e9e7;
    }
    .main-header h1 {
        color: #37352f;
        font-size: 2rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
    }
    .main-header p {
        color: #9b9a97;
        font-size: 1rem;
    }
    .text-input-area {
        background: #ffffff;
        padding: 2rem;
        border-radius: 6px;
        border: 1px solid #e9e9e7;
        margin: 2rem 0;
    }
    .text-input-area h3 {
        color: #37352f;
        margin-bottom: 1rem;
        font-weight: 600;
    }
    .sign-display-area {
        background: #f7f6f3;
        padding: 2rem;
        border-radius: 6px;
        border: 1px solid #e9e9e7;
        margin: 2rem 0;
        text-align: center;
    }
    .sign-display-area h2 {
        color: #2c3e50;
        margin-bottom: 1rem;
    }
    .letter-display {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        border: 1px solid #e0e0e0;
        margin: 1rem 0;
        text-align: center;
    }
    .letter-display h1 {
        color: #2c3e50;
        font-size: 4rem;
        margin: 0;
    }
    .letter-display p {
        color: #666;
        margin: 0.5rem 0 0 0;
    }
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
    }
    .stTextInput > div > div > input {
        border: 2px solid #e0e0e0;
        border-radius: 8px;
        font-size: 1.2rem;
        padding: 1rem;
    }
    .stTextInput > div > div > input:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.2);
    }
</style>
""", unsafe_allow_html=True)

# Initialize components
@st.cache_resource
def init_components():
    recognizer = MediaPipeSignRecognizer()
    db_service = DatabaseService()
    return recognizer, db_service

recognizer, db_service = init_components()

# Initialize session state
if 'input_text' not in st.session_state:
    st.session_state.input_text = ""
if 'current_letter_index' not in st.session_state:
    st.session_state.current_letter_index = 0
if 'letters_to_show' not in st.session_state:
    st.session_state.letters_to_show = []

# Header
st.markdown("""
<div class="main-header">
    <h1>Text to Sign Language</h1>
    <p>Convert text to sign language alphabet - Learn as you go</p>
</div>
""", unsafe_allow_html=True)

# Text input area
st.markdown("""
<div class="text-input-area">
    <h3>📝 Enter Text to Convert</h3>
    <p>Type any text and we'll show you how to sign each letter</p>
</div>
""", unsafe_allow_html=True)

# Text input
input_text = st.text_input(
    "Enter text to convert to sign language:",
    value=st.session_state.input_text,
    placeholder="Type your text here...",
    key="text_input"
)

# Process text
if input_text:
    # Convert to uppercase and filter only letters
    letters = [char.upper() for char in input_text if char.isalpha()]
    st.session_state.letters_to_show = letters
    st.session_state.input_text = input_text
    
    if letters:
        st.success(f"Found {len(letters)} letters: {', '.join(letters)}")
    else:
        st.warning("No letters found in the text. Please enter text with letters.")

# Display signs
if st.session_state.letters_to_show:
    st.markdown("""
    <div class="sign-display-area">
        <h2>✋ Sign Language Display</h2>
        <p>Here's how to sign each letter in your text</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Navigation
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col1:
        if st.button("⬅️ Previous", disabled=st.session_state.current_letter_index == 0):
            st.session_state.current_letter_index = max(0, st.session_state.current_letter_index - 1)
            st.rerun()
    
    with col2:
        current_letter = st.session_state.letters_to_show[st.session_state.current_letter_index]
        st.markdown(f"""
        <div class="letter-display">
            <h1>{current_letter}</h1>
            <p>Letter {st.session_state.current_letter_index + 1} of {len(st.session_state.letters_to_show)}</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        if st.button("Next ➡️", disabled=st.session_state.current_letter_index >= len(st.session_state.letters_to_show) - 1):
            st.session_state.current_letter_index = min(len(st.session_state.letters_to_show) - 1, st.session_state.current_letter_index + 1)
            st.rerun()
    
    # Progress bar
    progress = (st.session_state.current_letter_index + 1) / len(st.session_state.letters_to_show)
    st.progress(progress)
    
    # Show skeleton reference from database if available
    skeleton_ref = db_service.get_skeleton_reference(current_letter)
    if skeleton_ref:
        st.markdown("### 📖 Reference from Database")
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown(f"**Sign:** {skeleton_ref['sign_name']}")
            st.markdown(f"**Confidence:** {skeleton_ref['confidence']:.1%}")
            st.markdown(f"**Language:** {skeleton_ref['language']}")
            st.markdown(f"**Verified:** {'✅' if skeleton_ref['is_verified'] else '❌'}")
        
        with col2:
            # Create skeleton visualization
            skeleton_frame = recognizer.create_skeleton_from_landmarks(skeleton_ref['landmarks'])
            st.image(skeleton_frame, caption=f"Skeleton Reference for {current_letter}", use_container_width=True)
    
    # Instructions
    st.markdown(f"""
    <div class="letter-display">
        <h3>How to sign the letter '{current_letter}':</h3>
        <p>1. Position your hand in the sign for '{current_letter}'</p>
        <p>2. Hold the position clearly</p>
        <p>3. Use the camera below to practice</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Practice with camera
    st.markdown("### 📷 Practice with Camera")
    camera_input = st.camera_input(f"Practice signing the letter '{current_letter}'", key="practice_camera")
    
    if camera_input:
        # Process the image
        bytes_data = camera_input.getvalue()
        cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)
        
        if cv2_img is not None:
            # Get prediction with visualization
            predictions, annotated_frame = recognizer.predict_with_visualization(cv2_img)
            
            # Show annotated image with skeleton
            st.image(annotated_frame, caption="Hand Landmarks Detected", use_container_width=True)
            
            if predictions:
                best_prediction = max(predictions, key=lambda x: x.confidence)
                
                if best_prediction.sign_name == current_letter:
                    st.success(f"🎉 Perfect! You signed '{current_letter}' correctly!")
                    st.success(f"Confidence: {best_prediction.confidence:.1%}")
                else:
                    st.warning(f"📝 You signed '{best_prediction.sign_name}' instead of '{current_letter}'")
                    st.info("Keep practicing to get the right letter!")
            else:
                st.warning("No sign detected. Try again with a clearer hand position.")
        else:
            st.error("Could not process the image. Please try again.")
    
    # Quick navigation
    st.markdown("### 🎯 Quick Navigation")
    cols = st.columns(min(6, len(st.session_state.letters_to_show)))
    
    for i, letter in enumerate(st.session_state.letters_to_show):
        col_idx = i % 6
        with cols[col_idx]:
            if st.button(f"{letter}", key=f"nav_{letter}"):
                st.session_state.current_letter_index = i
                st.rerun()

# All letters display
if st.session_state.letters_to_show:
    st.markdown("### 📋 All Letters in Your Text")
    
    # Display all letters in a grid
    cols = st.columns(6)
    for i, letter in enumerate(st.session_state.letters_to_show):
        col_idx = i % 6
        with cols[col_idx]:
            is_current = i == st.session_state.current_letter_index
            button_style = "🔵" if is_current else "⚪"
            st.button(f"{button_style} {letter}", key=f"all_letters_{letter}", disabled=True)

# Quick actions
st.markdown("### ⚡ Quick Actions")
col1, col2, col3 = st.columns(3)

with col1:
    if st.button("🔄 Reset"):
        st.session_state.input_text = ""
        st.session_state.current_letter_index = 0
        st.session_state.letters_to_show = []
        st.rerun()

with col2:
    if st.button("🎯 Random Letter"):
        import random
        random_letter = random.choice([chr(i) for i in range(ord('A'), ord('Z') + 1)])
        st.session_state.input_text = random_letter
        st.session_state.letters_to_show = [random_letter]
        st.session_state.current_letter_index = 0
        st.rerun()

with col3:
    if st.button("📚 Learn Mode"):
        st.switch_page("pages/03_learn.py")

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #7f8c8d; padding: 2rem;">
    <h4>🎙️ Text to Sign Language</h4>
    <p>Convert any text to sign language alphabet - Learn as you go</p>
</div>
""", unsafe_allow_html=True)