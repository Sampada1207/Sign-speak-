import streamlit as st
import cv2
import numpy as np
import time
import sys
from pathlib import Path

# Add app directory to path
try:
    app_dir = Path(__file__).parent.parent
except NameError:
    app_dir = Path.cwd()
sys.path.append(str(app_dir))

from core.sign_recognition import MediaPipeSignRecognizer
from services.database_service import DatabaseService

st.set_page_config(page_title="Sign Recognition", page_icon="✋", layout="wide")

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
    .prediction-box {
        background: #ffffff;
        padding: 2rem;
        border-radius: 6px;
        border: 1px solid #e9e9e7;
        text-align: center;
        margin: 1rem 0;
    }
    .prediction-box h2 {
        color: #37352f;
        margin: 0 0 1rem 0;
        font-size: 3rem;
        font-weight: 600;
    }
    .prediction-box p {
        color: #9b9a97;
        margin: 0;
        font-size: 1.2rem;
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
if 'is_recording' not in st.session_state:
    st.session_state.is_recording = False
if 'last_prediction' not in st.session_state:
    st.session_state.last_prediction = None

# Header
st.markdown("""
<div class="main-header">
    <h1>Sign Recognition</h1>
    <p>Show alphabet signs to your camera for instant recognition</p>
</div>
""", unsafe_allow_html=True)

# Main interface
col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("### 📷 Camera")
    
    # Camera input
    camera_input = st.camera_input("Show your sign to the camera", key="main_camera")
    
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
                st.session_state.last_prediction = best_prediction
                
                # Display prediction
                st.markdown(f"""
                <div class="prediction-box">
                    <h2>{best_prediction.sign_name}</h2>
                    <p>Confidence: {best_prediction.confidence:.1%}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Save to database
                if st.button("💾 Save This Sign"):
                    sign_id = db_service.save_sign_data(
                        sign_name=best_prediction.sign_name,
                        landmarks=best_prediction.landmarks,
                        confidence_score=best_prediction.confidence,
                        language="ASL",
                        image_data=bytes_data
                    )
                    st.success(f"✅ Saved as '{best_prediction.sign_name}' (ID: {sign_id})")
                    
                    # Retrain model with new data
                    recognizer.auto_train_from_database()
                    st.info("🔄 Model retrained with new data!")
            else:
                st.warning("No sign detected. Try again with a clearer hand position.")
        else:
            st.error("Could not process the image. Please try again.")

with col2:
    st.markdown("### 📊 Statistics")
    
    # Database stats
    db_stats = db_service.get_sign_statistics()
    
    st.metric("Total Signs", db_stats['total_signs'])
    st.metric("Verified Signs", db_stats['verified_signs'])
    st.metric("Unique Signs", db_stats['unique_signs'])
    
    # Recent signs
    st.markdown("### Recent Signs")
    recent_signs = db_service.get_all_signs(limit=3)
    
    if recent_signs:
        for sign in recent_signs:
            st.write(f"• {sign.sign_name} ({sign.confidence_score:.1%})")
    else:
        st.info("No signs saved yet")
    
    # Quick actions
    st.markdown("### ⚡ Quick Actions")
    
    if st.button("📚 Learn Mode"):
        st.switch_page("pages/03_learn.py")
    
    if st.button("📝 Manage Signs"):
        st.switch_page("pages/05_sign_management.py")
    
    if st.button("🔄 Clear Database"):
        if st.button("⚠️ Confirm Clear", type="secondary"):
            # Clear all signs
            db = db_service.get_session()
            try:
                db.query(db_service.SignData).delete()
                db.commit()
                st.success("Database cleared!")
                st.rerun()
            except Exception as e:
                st.error(f"Error clearing database: {e}")
            finally:
                db.close()

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #7f8c8d; padding: 2rem;">
    <h4>✋ Sign Language Recognition</h4>
    <p>Simple, clean, and functional sign recognition</p>
</div>
""", unsafe_allow_html=True)