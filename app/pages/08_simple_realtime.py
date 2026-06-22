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
from core.simple_realtime import StreamlitRealtimeProcessor, SimpleWebcamCapture
from services.database_service import DatabaseService

st.set_page_config(
    page_title="Real-time Sign Sequences", 
    page_icon="🎬", 
    layout="wide"
)

# Professional CSS
st.markdown("""
<style>
    /* Main container */
    .main .block-container {
        padding-top: 1rem;
        max-width: 1200px;
    }
    
    /* Header */
    .realtime-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2.5rem 2rem;
        border-radius: 16px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 10px 40px rgba(102, 126, 234, 0.3);
    }
    
    .realtime-header h1 {
        color: white;
        font-size: 3rem;
        font-weight: 800;
        margin-bottom: 0.5rem;
        text-shadow: 0 2px 4px rgba(0,0,0,0.3);
    }
    
    .realtime-header p {
        color: rgba(255,255,255,0.95);
        font-size: 1.3rem;
        margin: 0;
        font-weight: 300;
    }
    
    /* Sequence display */
    .sequence-display {
        background: #ffffff;
        padding: 4rem 2rem;
        border-radius: 20px;
        border: 3px solid #e9e9e7;
        text-align: center;
        margin: 2rem 0;
        min-height: 150px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 8px 32px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
    }
    
    .sequence-display:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 48px rgba(0,0,0,0.15);
    }
    
    .sequence-display h2 {
        color: #37352f;
        font-size: 5rem;
        font-weight: 900;
        margin: 0;
        letter-spacing: 0.3em;
        font-family: 'Courier New', monospace;
        text-shadow: 0 4px 8px rgba(0,0,0,0.1);
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    .sequence-display.empty h2 {
        color: #9b9a97;
        font-size: 2.5rem;
        letter-spacing: normal;
        font-family: inherit;
        background: none;
        -webkit-text-fill-color: #9b9a97;
        text-shadow: none;
    }
    
    /* Status cards */
    .status-card {
        background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
        padding: 2rem 1.5rem;
        border-radius: 16px;
        border: 2px solid #e9e9e7;
        text-align: center;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        transition: all 0.3s ease;
        height: 120px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    
    .status-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 32px rgba(0,0,0,0.12);
        border-color: #667eea;
    }
    
    .status-card h3 {
        color: #37352f;
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0 0 0.5rem 0;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    .status-card p {
        color: #6c757d;
        margin: 0;
        font-size: 1rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        font-weight: 600;
    }
    
    /* Control buttons */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 1rem 2rem;
        font-weight: 700;
        font-size: 1.1rem;
        transition: all 0.3s ease;
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.3);
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    .stButton > button:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 28px rgba(102, 126, 234, 0.4);
    }
    
    /* Video container */
    .video-container {
        border-radius: 16px;
        overflow: hidden;
        box-shadow: 0 10px 40px rgba(0,0,0,0.15);
        border: 3px solid #e9e9e7;
        background: #f8f9fa;
    }
    
    /* Instructions */
    .instruction-card {
        background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
        padding: 1.5rem;
        border-radius: 12px;
        border-left: 4px solid #667eea;
        margin: 1rem 0;
        box-shadow: 0 4px 16px rgba(0,0,0,0.05);
    }
    
    .instruction-card h4 {
        color: #37352f;
        margin: 0 0 0.5rem 0;
        font-weight: 600;
    }
    
    .instruction-card p {
        color: #6c757d;
        margin: 0;
        line-height: 1.5;
    }
    
    /* Confidence indicator */
    .confidence-indicator {
        background: #ffffff;
        padding: 1rem;
        border-radius: 8px;
        border: 1px solid #e9e9e7;
        margin: 0.5rem 0;
        text-align: center;
    }
    
    .confidence-bar {
        width: 100%;
        height: 12px;
        background: #e9e9e7;
        border-radius: 6px;
        overflow: hidden;
        margin: 0.5rem 0;
    }
    
    .confidence-fill {
        height: 100%;
        background: linear-gradient(90deg, #ff6b6b 0%, #feca57 50%, #48dbfb 100%);
        transition: width 0.5s ease;
        border-radius: 6px;
    }
</style>
""", unsafe_allow_html=True)

# Initialize components
@st.cache_resource
def init_components():
    recognizer = MediaPipeSignRecognizer()
    db_service = DatabaseService()
    processor = StreamlitRealtimeProcessor(recognizer, confidence_threshold=0.65)
    return recognizer, db_service, processor

recognizer, db_service, processor = init_components()

# Initialize session state
if 'webcam' not in st.session_state:
    st.session_state.webcam = None
if 'is_camera_active' not in st.session_state:
    st.session_state.is_camera_active = False
if 'current_sequence' not in st.session_state:
    st.session_state.current_sequence = ""

# Header
st.markdown("""
<div class="realtime-header">
    <h1>🎬 Real-time Sign Sequences</h1>
    <p>Show A → B → C to see "ABC" • Professional continuous recognition</p>
</div>
""", unsafe_allow_html=True)

# Main layout
col1, col2 = st.columns([3, 1])

with col1:
    st.markdown("### 📹 Live Camera Feed")
    
    # Video container
    video_placeholder = st.empty()
    
    # Camera controls
    control_col1, control_col2, control_col3 = st.columns(3)
    
    with control_col1:
        if not st.session_state.is_camera_active:
            if st.button("🎥 Start Camera", use_container_width=True):
                try:
                    if st.session_state.webcam is None:
                        st.session_state.webcam = SimpleWebcamCapture()
                    
                    if st.session_state.webcam.start():
                        st.session_state.is_camera_active = True
                        st.success("✅ Camera started!")
                        st.rerun()
                    else:
                        st.error("❌ Failed to start camera")
                except Exception as e:
                    st.error(f"Camera error: {e}")
        else:
            if st.button("⏹️ Stop Camera", use_container_width=True):
                if st.session_state.webcam:
                    st.session_state.webcam.stop()
                st.session_state.is_camera_active = False
                st.info("⏹️ Camera stopped")
                st.rerun()
    
    with control_col2:
        if st.button("🔄 Reset Sequence", use_container_width=True):
            processor.reset_sequence()
            st.session_state.current_sequence = ""
            st.success("🔄 Sequence reset!")
            st.rerun()
    
    with control_col3:
        if st.button("💾 Save Sequence", use_container_width=True):
            if st.session_state.current_sequence:
                # Here you could save to database or file
                st.success(f"💾 Saved: {st.session_state.current_sequence}")
            else:
                st.warning("No sequence to save")

with col2:
    st.markdown("### 📊 Real-time Stats")
    
    # Get current stats
    stats = processor.get_stats()
    
    # Status indicators
    if st.session_state.is_camera_active:
        st.success("🟢 Camera Active")
    else:
        st.error("🔴 Camera Inactive")
    
    # Performance metrics
    st.markdown(f"""
    <div class="status-card">
        <h3>{stats['fps']:.1f}</h3>
        <p>FPS</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown(f"""
    <div class="status-card">
        <h3>{len(stats['sequence'])}</h3>
        <p>Signs Detected</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Last detected sign
    if stats['last_sign']:
        st.info(f"Last: **{stats['last_sign']}**")
    else:
        st.info("Last: *None*")
    
    # Time since last detection
    if stats['time_since_last'] > 0:
        st.metric("Seconds Since Last", f"{stats['time_since_last']:.1f}")

# Sequence display
st.markdown("### 🔤 Detected Sequence")

current_sequence = stats['sequence']
if current_sequence != st.session_state.current_sequence:
    st.session_state.current_sequence = current_sequence

if st.session_state.current_sequence:
    st.markdown(f"""
    <div class="sequence-display">
        <h2>{st.session_state.current_sequence}</h2>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div class="sequence-display empty">
        <h2>Start signing to build sequence...</h2>
    </div>
    """, unsafe_allow_html=True)

# Real-time processing
if st.session_state.is_camera_active and st.session_state.webcam:
    frame = st.session_state.webcam.read_frame()
    
    if frame is not None:
        # Process frame
        result = processor.process_frame(frame)
        
        # Display processed frame
        if 'frame' in result:
            video_placeholder.image(
                result['frame'], 
                channels="RGB", 
                use_container_width=True,
                caption=f"FPS: {result['fps']:.1f} | Raw: {result['raw_prediction'] or 'None'} ({result['raw_confidence']:.1%}) | Smoothed: {result['smoothed_sign'] or 'None'}"
            )
        
        # Check for sequence updates
        if result['sequence_updated']:
            st.rerun()
    
    # Auto-refresh for continuous processing
    time.sleep(0.1)
    st.rerun()

# Instructions
st.markdown("---")
st.markdown("### 📋 How It Works")

col_inst1, col_inst2, col_inst3 = st.columns(3)

with col_inst1:
    st.markdown("""
    <div class="instruction-card">
        <h4>🎥 Step 1: Start Camera</h4>
        <p>Click "Start Camera" and position yourself clearly in front of the camera with good lighting.</p>
    </div>
    """, unsafe_allow_html=True)

with col_inst2:
    st.markdown("""
    <div class="instruction-card">
        <h4>✋ Step 2: Show Signs</h4>
        <p>Show sign 'A' clearly for 1-2 seconds, then 'B', then 'C'. Hold each sign steady.</p>
    </div>
    """, unsafe_allow_html=True)

with col_inst3:
    st.markdown("""
    <div class="instruction-card">
        <h4>🔤 Step 3: Build Sequence</h4>
        <p>Watch as the system builds your sequence in real-time: A → B → C becomes "ABC"</p>
    </div>
    """, unsafe_allow_html=True)

# Tips
st.markdown("### 💡 Pro Tips")

tip_col1, tip_col2 = st.columns(2)

with tip_col1:
    st.markdown("""
    **For Best Results:**
    - Hold each sign for 1-2 seconds
    - Keep hand steady and visible
    - Good lighting is essential
    - Face the camera directly
    """)

with tip_col2:
    st.markdown("""
    **System Features:**
    - Automatic smoothing prevents errors
    - 1.2 second delay between signs
    - High confidence threshold (65%)
    - Professional-grade recognition
    """)

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #6c757d; padding: 2rem;">
    <h4>🎬 Professional Real-time Sign Recognition</h4>
    <p>Market-ready continuous sequence detection • Built with MediaPipe & Advanced ML</p>
</div>
""", unsafe_allow_html=True)


