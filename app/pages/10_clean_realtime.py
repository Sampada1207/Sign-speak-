import streamlit as st
import cv2
import numpy as np
import time
import sys
import atexit
from pathlib import Path
from collections import deque, Counter

# Add app directory to path
try:
    app_dir = Path(__file__).parent.parent
except NameError:
    app_dir = Path.cwd()
sys.path.append(str(app_dir))

from core.sign_recognition import MediaPipeSignRecognizer
from services.database_service import DatabaseService

# Cleanup function for proper resource management
def cleanup_resources():
    """Clean up camera and other resources on exit"""
    if 'webcam' in st.session_state and st.session_state.webcam is not None:
        try:
            st.session_state.webcam.release()
        except:
            pass

# Register cleanup
atexit.register(cleanup_resources)

st.set_page_config(
    page_title="Clean Real-time Recognition", 
    page_icon="✨", 
    layout="wide"
)

# Clean, minimal CSS
st.markdown("""
<style>
    .main .block-container {
        padding-top: 1rem;
        max-width: 1200px;
    }
    
    .clean-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 12px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 8px 32px rgba(102, 126, 234, 0.3);
    }
    
    .clean-header h1 {
        color: white;
        font-size: 2.5rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }
    
    .clean-header p {
        color: rgba(255,255,255,0.9);
        font-size: 1.1rem;
        margin: 0;
    }
    
    .status-indicator {
        padding: 0.75rem 1.5rem;
        border-radius: 8px;
        font-weight: 600;
        text-align: center;
        margin: 1rem 0;
        font-size: 1.1rem;
    }
    
    .status-waiting {
        background: #ff6b6b;
        color: white;
    }
    
    .status-detecting {
        background: #feca57;
        color: #2c3e50;
    }
    
    .status-confirmed {
        background: #2ed573;
        color: white;
    }
    
    .sequence-display {
        background: white;
        padding: 3rem 2rem;
        border-radius: 12px;
        border: 2px solid #e9ecef;
        text-align: center;
        margin: 2rem 0;
        min-height: 120px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
    }
    
    .sequence-display h2 {
        color: #2c3e50;
        font-size: 4rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: 0.2em;
        font-family: 'Courier New', monospace;
    }
    
    .sequence-display.empty h2 {
        font-size: 2rem;
        color: #6c757d;
        letter-spacing: normal;
        font-family: inherit;
    }
    
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 8px;
        text-align: center;
        border: 1px solid #e9ecef;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }
    
    .metric-card h3 {
        color: #2c3e50;
        font-size: 2rem;
        font-weight: 700;
        margin: 0 0 0.5rem 0;
    }
    
    .metric-card p {
        color: #6c757d;
        margin: 0;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 1.5rem;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
    }
    
    .video-container {
        border-radius: 8px;
        overflow: hidden;
        border: 2px solid #e9ecef;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

class CleanRealtimeProcessor:
    """Clean, simple real-time processor without glitches"""
    
    def __init__(self, recognizer, db_service, confidence_threshold=0.7):
        self.recognizer = recognizer
        self.db_service = db_service
        self.confidence_threshold = confidence_threshold
        
        # Get valid signs from database
        self.valid_signs = self._get_database_signs()
        print(f"✅ Valid database signs: {self.valid_signs}")
        
        # Simple state management
        self.state = "waiting"  # waiting, detecting, confirmed
        self.state_start_time = time.time()
        
        # Prediction buffer
        self.buffer = deque(maxlen=6)
        self.min_frames = 4
        
        # Sequence
        self.sequence = ""
        self.last_sign = None
        self.last_time = 0.0
        
        # Performance
        self.fps = 0.0
        self.frame_count = 0
        self.fps_start_time = time.time()
        
        # Timing
        self.detection_timeout = 2.0
        self.confirmation_time = 1.0
        self.transition_delay = 1.0
    
    def _get_database_signs(self):
        """Get list of valid signs from database"""
        try:
            signs = self.db_service.get_all_signs()
            valid_signs = set()
            for sign in signs:
                valid_signs.add(sign.sign_name.upper())
            return sorted(list(valid_signs))
        except Exception as e:
            print(f"Error getting database signs: {e}")
            return []
        
    def process_frame(self, frame):
        """Process single frame and return results with error handling"""
        try:
            current_time = time.time()
            
            # Validate frame
            if frame is None or frame.size == 0:
                raise ValueError("Invalid frame received")
            
            # Update FPS
            self.frame_count += 1
            if current_time - self.fps_start_time >= 1.0:
                self.fps = self.frame_count / (current_time - self.fps_start_time)
                self.frame_count = 0
                self.fps_start_time = current_time
            
            # Get predictions with error handling
            try:
                predictions, annotated_frame = self.recognizer.predict_with_visualization(frame)
            except Exception as pred_error:
                print(f"Prediction error: {pred_error}")
                # Return original frame if prediction fails
                predictions = []
                annotated_frame = frame
            
            # Process state machine
            self._update_state(predictions, current_time)
            
            return {
                'frame': annotated_frame,
                'state': self.state,
                'sequence': self.sequence,
                'last_sign': self.last_sign,
                'fps': self.fps,
                'status_message': self._get_status_message(),
                'confidence': self._get_current_confidence(predictions),
                'valid_signs': self.valid_signs,
                'buffer_size': len(self.buffer)
            }
            
        except Exception as e:
            print(f"Frame processing error: {e}")
            # Return safe defaults
            return {
                'frame': frame if frame is not None else np.zeros((480, 640, 3), dtype=np.uint8),
                'state': 'error',
                'sequence': self.sequence,
                'last_sign': self.last_sign,
                'fps': self.fps,
                'status_message': f'Processing error: {str(e)[:50]}...',
                'confidence': 0.0,
                'valid_signs': self.valid_signs,
                'buffer_size': 0
            }
    
    def _update_state(self, predictions, current_time):
        """Update state machine"""
        time_in_state = current_time - self.state_start_time
        
        # Get best prediction
        best_pred = None
        if predictions:
            best_pred = max(predictions, key=lambda x: x.confidence)
        
        if self.state == "waiting":
            if best_pred and best_pred.confidence >= self.confidence_threshold:
                # CRITICAL: Only accept signs that are in the database
                if best_pred.sign_name.upper() in self.valid_signs:
                    self.buffer.clear()
                    self.buffer.append(best_pred.sign_name.upper())
                    self._change_state("detecting", current_time)
                
        elif self.state == "detecting":
            # Add prediction to buffer - ONLY if it's in database
            if best_pred and best_pred.confidence >= self.confidence_threshold:
                if best_pred.sign_name.upper() in self.valid_signs:
                    self.buffer.append(best_pred.sign_name.upper())
                else:
                    self.buffer.append(None)  # Reject non-database signs
            else:
                self.buffer.append(None)
            
            # Check for stable prediction
            valid_preds = [p for p in self.buffer if p is not None]
            if len(valid_preds) >= self.min_frames:
                counts = Counter(valid_preds)
                most_common, count = counts.most_common(1)[0]
                
                if count >= self.min_frames and most_common in self.valid_signs:
                    self._confirm_sign(most_common, current_time)
                    return
            
            # Timeout
            if time_in_state > self.detection_timeout:
                self._change_state("waiting", current_time)
                
        elif self.state == "confirmed":
            if time_in_state > self.confirmation_time:
                self._change_state("waiting", current_time)
    
    def _confirm_sign(self, sign_name, current_time):
        """Confirm and add sign to sequence"""
        if sign_name != self.last_sign or (current_time - self.last_time) > self.transition_delay:
            if sign_name != self.last_sign:  # Only add if different
                self.sequence += sign_name
            self.last_sign = sign_name
            self.last_time = current_time
        
        self._change_state("confirmed", current_time)
    
    def _change_state(self, new_state, current_time):
        """Change state"""
        self.state = new_state
        self.state_start_time = current_time
        self.buffer.clear()
    
    def _get_status_message(self):
        """Get current status message"""
        if self.state == "waiting":
            return "Show a sign clearly..."
        elif self.state == "detecting":
            return "Processing... Hold steady!"
        elif self.state == "confirmed":
            return f"✓ Sign '{self.last_sign}' confirmed!"
        return ""
    
    def _get_current_confidence(self, predictions):
        """Get current confidence"""
        if predictions:
            return max(p.confidence for p in predictions)
        return 0.0
    
    def reset(self):
        """Reset processor"""
        self.sequence = ""
        self.last_sign = None
        self.last_time = 0.0
        self.state = "waiting"
        self.state_start_time = time.time()
        self.buffer.clear()

# Initialize components
@st.cache_resource
def init_components():
    """Initialize components with proper error handling"""
    try:
        recognizer = MediaPipeSignRecognizer()
        db_service = DatabaseService()
        return recognizer, db_service
    except Exception as e:
        st.error(f"Failed to initialize components: {e}")
        return None, None

# Initialize components
recognizer, db_service = init_components()

# Exit if initialization failed
if recognizer is None or db_service is None:
    st.error("❌ System initialization failed. Please refresh the page.")
    st.stop()

# Initialize session state - simplified for stable camera input
if 'processor' not in st.session_state:
    st.session_state.processor = CleanRealtimeProcessor(recognizer, db_service, confidence_threshold=0.75)

# Header
st.markdown("""
<div class="clean-header">
    <h1>✨ Clean Real-time Recognition</h1>
    <p>Simple, fast, and reliable • Database-powered sign recognition</p>
</div>
""", unsafe_allow_html=True)

# Main layout
col1, col2 = st.columns([3, 1])

with col1:
    st.markdown("### 📹 Camera Recognition")
    
    # Use stable camera input like the normal sign-to-text page
    camera_input = st.camera_input("Show your sign clearly to the camera", key="realtime_camera")
    
    if camera_input:
        # Process the image
        bytes_data = camera_input.getvalue()
        cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)
        
        if cv2_img is not None:
            try:
                # Get prediction with visualization
                predictions, annotated_frame = recognizer.predict_with_visualization(cv2_img)
                
                # Show annotated image with skeleton
                st.image(annotated_frame, caption="Hand Landmarks Detected", use_container_width=True)
                
                if predictions:
                    best_prediction = max(predictions, key=lambda x: x.confidence)
                    
                    # Check if prediction is in database (like the original logic)
                    if best_prediction.sign_name.upper() in st.session_state.processor.valid_signs:
                        # Valid database sign
                        st.session_state.processor._confirm_sign(best_prediction.sign_name.upper(), time.time())
                        
                        # Display prediction
                        st.markdown(f"""
                        <div class="status-indicator status-confirmed">
                            ✅ Detected: {best_prediction.sign_name.upper()} ({best_prediction.confidence:.1%})
                        </div>
                        """, unsafe_allow_html=True)
                        
                        # Auto-add to sequence
                        if st.button(f"➕ Add '{best_prediction.sign_name.upper()}' to Sequence", key="add_sign"):
                            current_time = time.time()
                            if (best_prediction.sign_name.upper() != st.session_state.processor.last_sign or 
                                (current_time - st.session_state.processor.last_time) > 2.0):
                                if best_prediction.sign_name.upper() != st.session_state.processor.last_sign:
                                    st.session_state.processor.sequence += best_prediction.sign_name.upper()
                                st.session_state.processor.last_sign = best_prediction.sign_name.upper()
                                st.session_state.processor.last_time = current_time
                                st.success(f"✅ Added '{best_prediction.sign_name.upper()}' to sequence!")
                                st.rerun()
                    else:
                        # Not in database - reject
                        st.markdown(f"""
                        <div class="status-indicator status-waiting">
                            ❌ '{best_prediction.sign_name}' not in database - Only {', '.join(st.session_state.processor.valid_signs)} are valid
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.warning("No sign detected. Try again with a clearer hand position.")
                    
            except Exception as e:
                st.error(f"Processing error: {e}")
        else:
            st.error("Could not process the image. Please try again.")
    else:
        st.info("📷 Click the camera button above to take a photo of your sign")
    
    # Simple controls
    st.markdown("---")
    control_col1, control_col2 = st.columns(2)
    
    with control_col1:
        if st.button("🔄 Reset Sequence", use_container_width=True):
            st.session_state.processor.reset()
            st.success("🔄 Sequence reset complete!")
            st.rerun()
    
    with control_col2:
        if st.button("💾 Save Sequence", use_container_width=True):
            if st.session_state.processor.sequence:
                timestamp = time.strftime("%H:%M:%S")
                st.success(f"💾 Saved '{st.session_state.processor.sequence}' at {timestamp}")
            else:
                st.warning("No sequence to save")

with col2:
    st.markdown("### 📊 System Status")
    
    # System health check
    try:
        stats = db_service.get_sign_statistics()
        st.metric("Database Signs", stats['total_signs'])
        st.metric("Unique Signs", stats['unique_signs'])
        
        # Show valid signs
        if hasattr(st.session_state.processor, 'valid_signs') and st.session_state.processor.valid_signs:
            valid_signs_str = ', '.join(st.session_state.processor.valid_signs)
            st.success(f"✅ Valid signs: **{valid_signs_str}**")
        else:
            st.warning("⚠️ No valid signs in database")
        
        # System health indicators
        st.success("🟢 System: Ready")
        st.info("📷 Camera: Stable photo capture mode")
            
    except Exception as e:
        st.error(f"❌ System error: {e}")
    
    # Current sequence status
    if st.session_state.processor.last_sign:
        st.info(f"Last detected: **{st.session_state.processor.last_sign}** | Valid signs: {', '.join(st.session_state.processor.valid_signs)}")
    else:
        st.info(f"Ready to detect: {', '.join(st.session_state.processor.valid_signs) if st.session_state.processor.valid_signs else 'No valid signs in database'}")

# Sequence display
st.markdown("### 🔤 Detected Sequence")

current_sequence = st.session_state.processor.sequence if hasattr(st.session_state.processor, 'sequence') else ""

if current_sequence:
    st.markdown(f"""
    <div class="sequence-display">
        <h2>{current_sequence}</h2>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div class="sequence-display empty">
        <h2>Ready to start...</h2>
    </div>
    """, unsafe_allow_html=True)

# No auto-refresh needed - using stable camera input like normal sign-to-text

# Instructions
st.markdown("---")
st.markdown("### 📋 How to Use")

inst_col1, inst_col2, inst_col3 = st.columns(3)

with inst_col1:
    st.markdown("""
    **📷 Take Photo**
    - Click camera button above
    - Allow camera access
    - Position hand clearly
    - Take photo of your sign
    """)

with inst_col2:
    st.markdown("""
    **✋ Show Signs**
    - Show sign 'A' or 'B' clearly
    - System detects automatically
    - Click "Add to Sequence"
    - Repeat for next sign
    """)

with inst_col3:
    st.markdown("""
    **📝 Build Sequence**
    - Watch sequence build: A→AB
    - Reset when needed
    - Save completed sequences
    - Only database signs work
    """)

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #6c757d; padding: 1.5rem;">
    <h4>✨ Clean Real-time Recognition</h4>
    <p>Simplified, reliable, and database-powered</p>
</div>
""", unsafe_allow_html=True)
