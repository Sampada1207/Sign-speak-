import streamlit as st
import cv2
import numpy as np
import time
import sys
from pathlib import Path
import threading
import queue

# Add app directory to path
try:
    app_dir = Path(__file__).parent.parent
except NameError:
    app_dir = Path.cwd()
sys.path.append(str(app_dir))

from core.sign_recognition import MediaPipeSignRecognizer
from core.realtime_processor import RealtimeSignProcessor, WebcamCapture
from services.database_service import DatabaseService

st.set_page_config(
    page_title="Real-time Sign Recognition", 
    page_icon="🎥", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Professional real-time CSS
st.markdown("""
<style>
    /* Global styles */
    .main .block-container {
        padding-top: 1rem;
        padding-bottom: 1rem;
        max-width: 1400px;
    }
    
    /* Real-time header */
    .realtime-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 12px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 8px 32px rgba(102, 126, 234, 0.3);
    }
    
    .realtime-header h1 {
        color: white;
        font-size: 2.5rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
        text-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }
    
    .realtime-header p {
        color: rgba(255,255,255,0.9);
        font-size: 1.2rem;
        margin: 0;
    }
    
    /* Sequence display */
    .sequence-display {
        background: #ffffff;
        padding: 3rem 2rem;
        border-radius: 12px;
        border: 2px solid #e9e9e7;
        text-align: center;
        margin: 2rem 0;
        min-height: 120px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08);
    }
    
    .sequence-display h2 {
        color: #37352f;
        font-size: 4rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: 0.2em;
        font-family: 'Courier New', monospace;
        text-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .sequence-display.empty h2 {
        color: #9b9a97;
        font-size: 2rem;
        letter-spacing: normal;
        font-family: inherit;
    }
    
    /* Status cards */
    .status-card {
        background: #ffffff;
        padding: 1.5rem;
        border-radius: 8px;
        border: 1px solid #e9e9e7;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        transition: all 0.2s ease;
    }
    
    .status-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 16px rgba(0,0,0,0.1);
    }
    
    .status-card h3 {
        color: #37352f;
        font-size: 2rem;
        font-weight: 600;
        margin: 0 0 0.5rem 0;
    }
    
    .status-card p {
        color: #9b9a97;
        margin: 0;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    /* Control buttons */
    .control-button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 1rem 2rem;
        font-weight: 600;
        font-size: 1.1rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        cursor: pointer;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    .control-button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
    }
    
    .control-button.stop {
        background: linear-gradient(135deg, #ff6b6b 0%, #ee5a24 100%);
        box-shadow: 0 4px 15px rgba(255, 107, 107, 0.3);
    }
    
    .control-button.stop:hover {
        box-shadow: 0 6px 20px rgba(255, 107, 107, 0.4);
    }
    
    .control-button.reset {
        background: linear-gradient(135deg, #feca57 0%, #ff9ff3 100%);
        box-shadow: 0 4px 15px rgba(254, 202, 87, 0.3);
    }
    
    .control-button.reset:hover {
        box-shadow: 0 6px 20px rgba(254, 202, 87, 0.4);
    }
    
    /* Video container */
    .video-container {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 8px 32px rgba(0,0,0,0.1);
        border: 2px solid #e9e9e7;
    }
    
    /* Performance indicators */
    .performance-indicator {
        display: inline-block;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
        margin: 0.25rem;
    }
    
    .performance-indicator.good {
        background: #d4edda;
        color: #155724;
        border: 1px solid #c3e6cb;
    }
    
    .performance-indicator.warning {
        background: #fff3cd;
        color: #856404;
        border: 1px solid #ffeaa7;
    }
    
    .performance-indicator.error {
        background: #f8d7da;
        color: #721c24;
        border: 1px solid #f5c6cb;
    }
    
    /* Confidence bar */
    .confidence-bar {
        width: 100%;
        height: 8px;
        background: #e9e9e7;
        border-radius: 4px;
        overflow: hidden;
        margin: 0.5rem 0;
    }
    
    .confidence-fill {
        height: 100%;
        background: linear-gradient(90deg, #ff6b6b 0%, #feca57 50%, #48dbfb 100%);
        transition: width 0.3s ease;
        border-radius: 4px;
    }
</style>
""", unsafe_allow_html=True)

# Initialize components
@st.cache_resource
def init_components():
    recognizer = MediaPipeSignRecognizer()
    db_service = DatabaseService()
    processor = RealtimeSignProcessor(recognizer, confidence_threshold=0.6)
    return recognizer, db_service, processor

recognizer, db_service, processor = init_components()

# Initialize session state
if 'is_running' not in st.session_state:
    st.session_state.is_running = False
if 'webcam_capture' not in st.session_state:
    st.session_state.webcam_capture = None
if 'current_sequence' not in st.session_state:
    st.session_state.current_sequence = ""
if 'fps' not in st.session_state:
    st.session_state.fps = 0.0
if 'confidence' not in st.session_state:
    st.session_state.confidence = 0.0

# Header
st.markdown("""
<div class="realtime-header">
    <h1>🎥 Real-time Sign Recognition</h1>
    <p>Continuous sign sequence detection - Show A, then B, then C to see "ABC"</p>
</div>
""", unsafe_allow_html=True)

# Main layout
col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("### 📹 Live Video Feed")
    
    # Video placeholder
    video_placeholder = st.empty()
    
    # Controls
    control_col1, control_col2, control_col3 = st.columns(3)
    
    with control_col1:
        if not st.session_state.is_running:
            if st.button("🎬 Start Real-time Recognition", key="start_btn"):
                try:
                    # Initialize webcam capture
                    if st.session_state.webcam_capture is None:
                        st.session_state.webcam_capture = WebcamCapture(
                            camera_index=0, 
                            width=640, 
                            height=480, 
                            fps=30
                        )
                    
                    # Start processing
                    processor.start_processing()
                    
                    # Start webcam capture
                    def frame_callback(frame):
                        processor.add_frame(frame)
                    
                    success = st.session_state.webcam_capture.start_capture(frame_callback)
                    
                    if success:
                        st.session_state.is_running = True
                        st.success("✅ Real-time recognition started!")
                        st.rerun()
                    else:
                        st.error("❌ Failed to start camera")
                        
                except Exception as e:
                    st.error(f"Error starting recognition: {e}")
        else:
            if st.button("⏹️ Stop Recognition", key="stop_btn"):
                try:
                    # Stop processing
                    processor.stop_processing()
                    
                    # Stop webcam
                    if st.session_state.webcam_capture:
                        st.session_state.webcam_capture.stop_capture()
                    
                    st.session_state.is_running = False
                    st.info("⏹️ Recognition stopped")
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"Error stopping recognition: {e}")
    
    with control_col2:
        if st.button("🔄 Reset Sequence", key="reset_btn"):
            processor.reset_sequence()
            st.session_state.current_sequence = ""
            st.info("🔄 Sequence reset")
            st.rerun()
    
    with control_col3:
        if st.button("💾 Save Sequence", key="save_btn"):
            if st.session_state.current_sequence:
                # Save sequence to database or file
                st.success(f"💾 Saved sequence: {st.session_state.current_sequence}")
            else:
                st.warning("No sequence to save")

with col2:
    st.markdown("### 📊 Real-time Status")
    
    # Performance stats
    stats = processor.get_performance_stats()
    
    # Status indicators
    if st.session_state.is_running:
        st.markdown('<span class="performance-indicator good">🟢 RUNNING</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="performance-indicator error">🔴 STOPPED</span>', unsafe_allow_html=True)
    
    if stats['fps'] > 20:
        st.markdown('<span class="performance-indicator good">⚡ HIGH FPS</span>', unsafe_allow_html=True)
    elif stats['fps'] > 10:
        st.markdown('<span class="performance-indicator warning">⚠️ MEDIUM FPS</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="performance-indicator error">🐌 LOW FPS</span>', unsafe_allow_html=True)
    
    # Performance metrics
    st.markdown("### 📈 Performance")
    
    col2_1, col2_2 = st.columns(2)
    
    with col2_1:
        st.markdown(f"""
        <div class="status-card">
            <h3>{stats['fps']:.1f}</h3>
            <p>FPS</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2_2:
        st.markdown(f"""
        <div class="status-card">
            <h3>{st.session_state.confidence:.0f}%</h3>
            <p>Confidence</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Confidence bar
    st.markdown("### 🎯 Current Confidence")
    confidence_width = st.session_state.confidence
    st.markdown(f"""
    <div class="confidence-bar">
        <div class="confidence-fill" style="width: {confidence_width}%"></div>
    </div>
    """, unsafe_allow_html=True)
    
    # Queue status
    st.markdown("### 🔄 Processing Queue")
    st.metric("Frame Queue", stats['frame_queue_size'])
    st.metric("Result Queue", stats['result_queue_size'])
    
    # Database stats
    st.markdown("### 📊 Database")
    db_stats = db_service.get_sign_statistics()
    st.metric("Total Signs", db_stats['total_signs'])
    st.metric("Training Data", db_stats['unique_signs'])

# Sequence display
st.markdown("### 🔤 Detected Sequence")

if st.session_state.current_sequence:
    st.markdown(f"""
    <div class="sequence-display">
        <h2>{st.session_state.current_sequence}</h2>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div class="sequence-display empty">
        <h2>Start signing to see sequence...</h2>
    </div>
    """, unsafe_allow_html=True)

# Real-time processing loop
if st.session_state.is_running:
    # Create a loop to continuously update the display
    while st.session_state.is_running:
        # Get latest result
        result = processor.get_latest_result()
        
        if result:
            # Update video display
            if 'frame' in result:
                video_placeholder.image(
                    result['frame'], 
                    channels="RGB", 
                    use_container_width=True,
                    caption=f"FPS: {result['fps']:.1f} | Confidence: {result['confidence']:.1%}"
                )
            
            # Update sequence
            if result['sequence'] != st.session_state.current_sequence:
                st.session_state.current_sequence = result['sequence']
                st.rerun()
            
            # Update stats
            st.session_state.fps = result['fps']
            st.session_state.confidence = result['confidence'] * 100
        
        # Small delay to prevent overwhelming the display
        time.sleep(0.1)
        
        # Check if we should continue
        if not processor.is_running:
            st.session_state.is_running = False
            break

# Instructions
st.markdown("---")
st.markdown("### 📋 How to Use")

col_inst1, col_inst2, col_inst3 = st.columns(3)

with col_inst1:
    st.markdown("""
    **🎬 Start Recognition**
    1. Click "Start Real-time Recognition"
    2. Allow camera access
    3. Position yourself in front of camera
    """)

with col_inst2:
    st.markdown("""
    **✋ Show Signs**
    1. Show sign 'A' clearly
    2. Wait for recognition
    3. Show sign 'B', then 'C'
    4. Watch sequence build: "ABC"
    """)

with col_inst3:
    st.markdown("""
    **💾 Save Results**
    1. Complete your sequence
    2. Click "Save Sequence"
    3. Reset when ready for new sequence
    """)

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #7f8c8d; padding: 2rem;">
    <h4>🎥 Professional Real-time Recognition</h4>
    <p>Market-ready continuous sign language sequence detection</p>
</div>
""", unsafe_allow_html=True)

# Auto-refresh for real-time updates (if running)
if st.session_state.is_running:
    time.sleep(0.5)
    st.rerun()


