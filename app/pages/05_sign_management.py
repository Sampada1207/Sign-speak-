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

st.set_page_config(page_title="Sign Management", page_icon="📊", layout="wide")

# Clean, simple CSS
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    }
    .sign-card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        border: 1px solid #e0e0e0;
        margin: 1rem 0;
    }
    .sign-card h3 {
        color: #2c3e50;
        margin: 0 0 0.5rem 0;
    }
    .sign-card p {
        color: #666;
        margin: 0;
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
if 'uploaded_images' not in st.session_state:
    st.session_state.uploaded_images = []

# Header
st.markdown("""
<div class="main-header">
    <h1>📊 Sign Management</h1>
    <p>Add and manage sign language alphabet data</p>
</div>
""", unsafe_allow_html=True)

# Main interface
col1, col2 = st.columns([1, 1])

with col1:
    st.markdown("### 📷 Add New Signs")
    
    # Sign details form
    alphabet = [chr(i) for i in range(ord('A'), ord('Z') + 1)]
    sign_name = st.selectbox("Select Letter", ["Select a letter..."] + alphabet)
    
    if sign_name == "Select a letter...":
        sign_name = None
        
    language = st.selectbox("Language", ["ASL", "ISL", "BSL", "Other"])
    
    # Image input methods
    st.markdown("#### 📸 Image Input")
    
    # Camera input
    camera_input = st.camera_input("Take a photo of the sign", key="sign_camera")
    
    # File upload
    uploaded_file = st.file_uploader("Or upload an image file", type=['png', 'jpg', 'jpeg'])
    
    # Process button
    if st.button("💾 Process & Save Sign", type="primary"):
        if sign_name and (camera_input or uploaded_file):
            with st.spinner("Processing sign..."):
                # Get image data
                if camera_input:
                    image_data = camera_input
                else:
                    image_data = uploaded_file
                
                try:
                    # Convert to OpenCV format
                    bytes_data = image_data.getvalue()
                    cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)
                    
                    if cv2_img is not None:
                        # Process with MediaPipe and get visualization
                        predictions, annotated_frame = recognizer.predict_with_visualization(cv2_img)
                        
                        # Show annotated image
                        st.image(annotated_frame, caption="Hand Landmarks Detected", use_container_width=True)
                        
                        if predictions:
                            # Get best prediction
                            best_prediction = max(predictions, key=lambda x: x.confidence)
                            
                            # If confidence is too low, try to get better prediction
                            if best_prediction.confidence < 0.3:
                                st.info(f"🔧 Low confidence prediction: {best_prediction.sign_name} ({best_prediction.confidence:.1%})")
                                st.info("💡 Try adjusting your hand position for better recognition")
                            
                            # Save to database
                            sign_id = db_service.save_sign_data(
                                sign_name=sign_name.upper(),
                                landmarks=best_prediction.landmarks,
                                confidence_score=best_prediction.confidence,
                                language=language,
                                image_data=bytes_data
                            )
                            
                            st.success(f"✅ Saved '{sign_name.upper()}' with {best_prediction.confidence:.1%} confidence (ID: {sign_id})")
                            
                            # Force retrain model with new data
                            recognizer.auto_train_from_database()
                            st.info("🔄 Model retrained with new data!")
                        else:
                            # Save with manual landmarks
                            dummy_landmarks = [[[0.5, 0.5, 0.0] for _ in range(21)]]
                            
                            sign_id = db_service.save_sign_data(
                                sign_name=sign_name.upper(),
                                landmarks=dummy_landmarks,
                                confidence_score=0.5,
                                language=language,
                                image_data=bytes_data
                            )
                            
                            st.success(f"✅ Saved '{sign_name.upper()}' as manual entry (ID: {sign_id})")
                    else:
                        st.error("Could not process the image. Please try again.")
                        
                except Exception as e:
                    st.error(f"Error processing image: {str(e)}")
        else:
            st.warning("Please select a letter and provide an image.")

with col2:
    st.markdown("### 📋 Saved Signs")
    
    # Database statistics
    db_stats = db_service.get_sign_statistics()
    
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.metric("Total Signs", db_stats['total_signs'])
    with col_b:
        st.metric("Verified", db_stats['verified_signs'])
    with col_c:
        st.metric("Unique", db_stats['unique_signs'])
    
    # Show recent signs
    st.markdown("#### 📝 Recent Signs")
    recent_signs = db_service.get_all_signs(limit=10)
    
    if recent_signs:
        for sign in recent_signs:
            st.markdown(f"""
            <div class="sign-card">
                <h3>{sign.sign_name}</h3>
                <p>Language: {sign.language} | Confidence: {sign.confidence_score:.1%}</p>
                <p>Created: {sign.created_at.strftime('%Y-%m-%d %H:%M')}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No signs saved yet. Add some signs using the form on the left.")
    
    # Quick actions
    st.markdown("#### ⚡ Quick Actions")
    
    if st.button("🔄 Refresh"):
        st.rerun()
    
    if st.button("🗑️ Clear All Signs"):
        if st.button("⚠️ Confirm Clear", type="secondary"):
            db = db_service.get_session()
            try:
                db.query(db_service.SignData).delete()
                db.commit()
                st.success("All signs cleared!")
                st.rerun()
            except Exception as e:
                st.error(f"Error clearing signs: {e}")
            finally:
                db.close()
    
    if st.button("📊 Export Data"):
        signs = db_service.get_all_signs()
        if signs:
            import json
            export_data = []
            for sign in signs:
                export_data.append({
                    'sign_name': sign.sign_name,
                    'language': sign.language,
                    'confidence_score': sign.confidence_score,
                    'created_at': sign.created_at.isoformat()
                })
            
            st.download_button(
                label="💾 Download JSON",
                data=json.dumps(export_data, indent=2),
                file_name=f"signs_export_{int(time.time())}.json",
                mime="application/json"
            )
        else:
            st.warning("No signs to export")

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #7f8c8d; padding: 2rem;">
    <h4>📊 Sign Management</h4>
    <p>Simple and effective sign language data management</p>
</div>
""", unsafe_allow_html=True)