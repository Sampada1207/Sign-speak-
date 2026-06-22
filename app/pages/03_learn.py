import streamlit as st
import cv2
import numpy as np
import time
import sys
import os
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

st.set_page_config(page_title="Learn Alphabet", page_icon="📚", layout="wide")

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
    .letter-card {
        background: #ffffff;
        padding: 1.5rem;
        border-radius: 6px;
        border: 1px solid #e9e9e7;
        text-align: center;
        transition: all 0.2s ease;
        cursor: pointer;
        color: #37352f;
        margin: 0.5rem 0;
    }
    .letter-card:hover {
        border-color: #d9d9d7;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    .letter-card.selected {
        border-color: #667eea;
        background: linear-gradient(135deg, #f8f9ff 0%, #e8f0ff 100%);
        box-shadow: 0 10px 25px rgba(102, 126, 234, 0.2);
    }
    .letter-card h2 {
        color: #2c3e50;
        margin: 0 0 1rem 0;
        font-size: 3rem;
    }
    .letter-card p {
        color: #666;
        margin: 0;
    }
    .practice-area {
        background: white;
        padding: 2rem;
        border-radius: 15px;
        box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        border: 1px solid #e0e0e0;
        text-align: center;
        margin: 2rem 0;
    }
    .practice-area h2 {
        color: #2c3e50;
        margin-bottom: 1rem;
    }
    .practice-area p {
        color: #666;
        font-size: 1.1rem;
        line-height: 1.6;
    }
    .progress-bar {
        background: #e0e0e0;
        border-radius: 10px;
        height: 20px;
        margin: 1rem 0;
        overflow: hidden;
    }
    .progress-fill {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        height: 100%;
        border-radius: 10px;
        transition: width 0.5s ease;
        display: flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-weight: bold;
    }
    .alphabet-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
        gap: 1rem;
        margin: 2rem 0;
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
if 'selected_letter' not in st.session_state:
    st.session_state.selected_letter = None
if 'learned_letters' not in st.session_state:
    st.session_state.learned_letters = set()
if 'practice_mode' not in st.session_state:
    st.session_state.practice_mode = False
if 'letter_images' not in st.session_state:
    st.session_state.letter_images = {}

# Header
st.markdown("""
<div class="main-header">
    <h1>Learn Sign Language Alphabet</h1>
    <p>Master the alphabet with one picture per letter - Simple, Fast, Effective</p>
</div>
""", unsafe_allow_html=True)

# Alphabet
alphabet = [chr(i) for i in range(ord('A'), ord('Z') + 1)]

# Progress tracking
total_letters = len(alphabet)
learned_count = len(st.session_state.learned_letters)
progress_percent = (learned_count / total_letters) * 100 if total_letters > 0 else 0

# Progress section
st.markdown("### 📊 Learning Progress")
col1, col2, col3 = st.columns([3, 1, 1])

with col1:
    st.markdown(f"""
    <div class="progress-bar">
        <div class="progress-fill" style="width: {progress_percent}%">
            {progress_percent:.1f}%
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.metric("Learned", f"{learned_count}/{total_letters}")

with col3:
    st.metric("Remaining", f"{total_letters - learned_count}")

# Mode selection
st.markdown("### 🎯 Learning Mode")
col1, col2 = st.columns(2)

with col1:
    if st.button("📚 Learn New Letter", use_container_width=True, type="primary"):
        st.session_state.practice_mode = False
        st.rerun()

with col2:
    if st.button("🎯 Practice Learned Letters", use_container_width=True):
        st.session_state.practice_mode = True
        st.rerun()

# Main content based on mode
if st.session_state.practice_mode:
    # Practice Mode
    st.markdown("### 🎯 Practice Mode")
    
    if st.session_state.learned_letters:
        st.markdown("""
        <div class="practice-area">
            <h2>Practice Your Learned Letters</h2>
            <p>Use your camera to practice the letters you've learned. The system will recognize your signs and give you feedback.</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Camera for practice
        camera_input = st.camera_input("Practice your sign", key="practice_camera")
        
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
                    
                    # Check if user is practicing a specific letter (from learned letters)
                    if st.session_state.learned_letters:
                        # Get reference for comparison if available
                        for learned_letter in st.session_state.learned_letters:
                            skeleton_ref = db_service.get_skeleton_reference(learned_letter)
                            if skeleton_ref and best_prediction.sign_name == learned_letter:
                                # Compare with reference
                                comparison_result = recognizer.compare_with_reference(
                                    best_prediction.landmarks,
                                    skeleton_ref['landmarks'],
                                    learned_letter
                                )
                                
                                if comparison_result['is_wrong_sign']:
                                    st.error(comparison_result['feedback'])
                                    st.warning(f"Similarity Score: {comparison_result['similarity_score']:.1%}")
                                else:
                                    st.success(comparison_result['feedback'])
                                    st.info(f"Similarity Score: {comparison_result['similarity_score']:.1%}")
                                break
                        else:
                            # No specific comparison, show general feedback
                            if best_prediction.sign_name in st.session_state.learned_letters:
                                st.success(f"🎉 Great! You signed '{best_prediction.sign_name}' with {best_prediction.confidence:.1%} confidence!")
                            else:
                                st.info(f"📝 You signed '{best_prediction.sign_name}' - Keep practicing to learn this letter!")
                    else:
                        # No learned letters yet
                        st.info(f"📝 You signed '{best_prediction.sign_name}' - Keep practicing to learn this letter!")
                else:
                    st.warning("No sign detected. Try again with a clearer hand position.")
            else:
                st.error("Could not process the image. Please try again.")
    else:
        st.info("You haven't learned any letters yet. Start with the Learn Mode!")
        
else:
    # Learn Mode
    st.markdown("### 📚 Learn Mode")
    
    if st.session_state.selected_letter:
        st.markdown(f"""
        <div class="practice-area">
            <h2>Learning Letter: {st.session_state.selected_letter}</h2>
            <p>Take a picture of yourself signing the letter <strong>{st.session_state.selected_letter}</strong>. This will be your reference for this letter.</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Show skeleton reference from database if available
        skeleton_ref = db_service.get_skeleton_reference(st.session_state.selected_letter)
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
                st.image(skeleton_frame, caption=f"Skeleton Reference for {st.session_state.selected_letter}", use_container_width=True)
        else:
            st.info(f"No reference data found for letter '{st.session_state.selected_letter}' in database. You'll be creating the first reference!")
        
        # Camera input for learning
        camera_input = st.camera_input(f"Take a picture signing the letter {st.session_state.selected_letter}", key="learn_camera")
        
        if camera_input:
            # Process and save the image
            bytes_data = camera_input.getvalue()
            cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)
            
            if cv2_img is not None:
                # Get prediction with visualization
                predictions, annotated_frame = recognizer.predict_with_visualization(cv2_img)
                
                # Show annotated image with skeleton
                st.image(annotated_frame, caption="Hand Landmarks Detected", use_container_width=True)
                
                if predictions:
                    best_prediction = max(predictions, key=lambda x: x.confidence)
                    
                    # Check if there's a reference to compare against
                    if skeleton_ref:
                        # Compare with reference to detect wrong signs
                        comparison_result = recognizer.compare_with_reference(
                            best_prediction.landmarks,
                            skeleton_ref['landmarks'],
                            st.session_state.selected_letter
                        )
                        
                        # Display feedback based on comparison
                        if comparison_result['is_wrong_sign']:
                            st.error(comparison_result['feedback'])
                            st.warning(f"Similarity Score: {comparison_result['similarity_score']:.1%}")
                            st.info("Please try again with the correct sign position.")
                            st.stop()  # Don't save wrong signs
                        else:
                            st.success(comparison_result['feedback'])
                            st.info(f"Similarity Score: {comparison_result['similarity_score']:.1%}")
                    
                    # Save to database (only if not wrong sign)
                    sign_id = db_service.save_sign_data(
                        sign_name=st.session_state.selected_letter,
                        landmarks=best_prediction.landmarks,
                        confidence_score=best_prediction.confidence,
                        language="ASL"
                    )
                    
                    # Store image reference
                    st.session_state.letter_images[st.session_state.selected_letter] = {
                        'image': camera_input,
                        'confidence': best_prediction.confidence,
                        'sign_id': sign_id
                    }
                    
                    st.success(f"🎉 Letter '{st.session_state.selected_letter}' learned successfully!")
                    st.success(f"Confidence: {best_prediction.confidence:.1%}")
                    
                    # Mark as learned
                    st.session_state.learned_letters.add(st.session_state.selected_letter)
                    
                    # Clear selection
                    st.session_state.selected_letter = None
                    st.rerun()
                else:
                    st.warning("No hand detected. Please make sure your hand is visible and try again.")
            else:
                st.error("Could not process the image. Please try again.")
    else:
        st.info("Select a letter from the alphabet below to start learning")

# Alphabet grid
st.markdown("### 🔤 Alphabet")
st.markdown("Click on any letter to learn it")

# Create alphabet grid
cols = st.columns(6)  # 6 columns for alphabet grid

for i, letter in enumerate(alphabet):
    col_idx = i % 6
    
    with cols[col_idx]:
        # Determine if learned
        is_learned = letter in st.session_state.learned_letters
        is_selected = st.session_state.selected_letter == letter
        
        # Button text
        button_text = f"✅ {letter}" if is_learned else f"📝 {letter}"
        
        if st.button(button_text, key=f"letter_{letter}", use_container_width=True):
            if not is_learned:
                st.session_state.selected_letter = letter
                st.rerun()
            else:
                st.info(f"Letter '{letter}' is already learned! Switch to Practice Mode to practice it.")

# Quick actions
st.markdown("### ⚡ Quick Actions")
col1, col2, col3 = st.columns(3)

with col1:
    if st.button("🔄 Reset Progress"):
        st.session_state.learned_letters = set()
        st.session_state.selected_letter = None
        st.session_state.letter_images = {}
        st.success("Progress reset! Start learning from the beginning.")
        st.rerun()

with col2:
    if st.button("📊 View Statistics"):
        if st.session_state.learned_letters:
            st.success(f"Learned letters: {', '.join(sorted(st.session_state.learned_letters))}")
        else:
            st.info("No letters learned yet.")

with col3:
    if st.button("🎯 Random Letter"):
        remaining_letters = [letter for letter in alphabet if letter not in st.session_state.learned_letters]
        if remaining_letters:
            import random
            st.session_state.selected_letter = random.choice(remaining_letters)
            st.rerun()
        else:
            st.success("🎉 Congratulations! You've learned all letters!")

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #7f8c8d; padding: 2rem;">
    <h4>📚 Sign Language Alphabet Learning</h4>
    <p>Learn one letter at a time with just one picture - Simple, Fast, Effective</p>
</div>
""", unsafe_allow_html=True)