import cv2
import numpy as np
import time
from collections import deque, Counter
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

@dataclass
class SimpleSignPrediction:
    """Simple prediction for streamlit real-time processing"""
    sign_name: str
    confidence: float
    timestamp: float

class StreamlitRealtimeProcessor:
    """Simplified real-time processor optimized for Streamlit"""
    
    def __init__(self, recognizer, confidence_threshold: float = 0.55):
        self.recognizer = recognizer
        self.confidence_threshold = confidence_threshold
        
        # Prediction smoothing
        self.prediction_buffer = deque(maxlen=8)  # Keep last 8 predictions
        self.min_stable_count = 4  # Need 4 consistent predictions
        
        # Sequence management
        self.current_sequence = ""
        self.last_detected_sign = None
        self.last_detection_time = 0.0
        self.transition_delay = 1.2  # 1.2 seconds between different signs
        self.sequence_timeout = 4.0  # Reset after 4 seconds of inactivity
        
        # Performance tracking
        self.fps = 0.0
        self.frame_count = 0
        self.last_fps_time = time.time()
        
    def process_frame(self, frame: np.ndarray) -> Dict[str, Any]:
        """Process a single frame and return results"""
        current_time = time.time()
        
        # Update FPS
        self.frame_count += 1
        if current_time - self.last_fps_time >= 1.0:
            self.fps = self.frame_count / (current_time - self.last_fps_time)
            self.frame_count = 0
            self.last_fps_time = current_time
        
        # Get predictions
        predictions, annotated_frame = self.recognizer.predict_with_visualization(frame)
        
        # Find best prediction
        best_prediction = None
        raw_confidence = 0.0
        
        if predictions:
            best_prediction = max(predictions, key=lambda x: x.confidence)
            raw_confidence = best_prediction.confidence
            
            # Only consider high-confidence predictions
            if best_prediction.confidence >= self.confidence_threshold:
                simple_pred = SimpleSignPrediction(
                    sign_name=best_prediction.sign_name,
                    confidence=best_prediction.confidence,
                    timestamp=current_time
                )
                self.prediction_buffer.append(simple_pred)
            else:
                # Add None for low confidence
                self.prediction_buffer.append(None)
        else:
            # Add None for no prediction
            self.prediction_buffer.append(None)
        
        # Get smoothed prediction
        smoothed_sign = self._get_smoothed_prediction()
        
        # Update sequence
        sequence_updated = self._update_sequence(smoothed_sign, current_time)
        
        return {
            'frame': annotated_frame,
            'raw_prediction': best_prediction.sign_name if best_prediction else None,
            'raw_confidence': raw_confidence,
            'smoothed_sign': smoothed_sign,
            'sequence': self.current_sequence,
            'sequence_updated': sequence_updated,
            'fps': self.fps,
            'timestamp': current_time
        }
    
    def _get_smoothed_prediction(self) -> Optional[str]:
        """Get smoothed prediction using majority vote"""
        if not self.prediction_buffer:
            return None
        
        # Get recent valid predictions
        recent_predictions = [p for p in list(self.prediction_buffer)[-6:] if p is not None]
        
        if len(recent_predictions) < 3:  # Need at least 3 valid predictions
            return None
        
        # Count occurrences
        sign_counts = Counter([p.sign_name for p in recent_predictions])
        
        # Get most common sign
        most_common = sign_counts.most_common(1)
        if not most_common:
            return None
        
        most_common_sign, count = most_common[0]
        
        # Need at least 4 occurrences for stability
        if count >= self.min_stable_count:
            return most_common_sign
        
        return None
    
    def _update_sequence(self, smoothed_sign: Optional[str], current_time: float) -> bool:
        """Update the sign sequence"""
        # Check for sequence timeout
        if self.last_detection_time > 0 and current_time - self.last_detection_time > self.sequence_timeout:
            # Don't reset automatically - let user reset manually
            pass
        
        # Add new sign to sequence
        if smoothed_sign and smoothed_sign != self.last_detected_sign:
            # Check minimum transition delay
            time_since_last = current_time - self.last_detection_time if self.last_detection_time > 0 else float('inf')
            
            if time_since_last >= self.transition_delay:
                # Add to sequence
                self.current_sequence += smoothed_sign
                self.last_detected_sign = smoothed_sign
                self.last_detection_time = current_time
                return True
        
        return False
    
    def reset_sequence(self):
        """Reset the current sequence"""
        self.current_sequence = ""
        self.last_detected_sign = None
        self.last_detection_time = 0.0
        self.prediction_buffer.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get current statistics"""
        return {
            'sequence': self.current_sequence,
            'sequence_length': len(self.current_sequence),
            'last_sign': self.last_detected_sign,
            'fps': self.fps,
            'buffer_size': len(self.prediction_buffer),
            'time_since_last': time.time() - self.last_detection_time if self.last_detection_time > 0 else 0
        }

class SimpleWebcamCapture:
    """Simple webcam capture for Streamlit"""
    
    def __init__(self, camera_index: int = 0):
        self.camera_index = camera_index
        self.cap = None
        
    def start(self) -> bool:
        """Start camera capture"""
        try:
            self.cap = cv2.VideoCapture(self.camera_index)
            if not self.cap.isOpened():
                return False
            
            # Set camera properties for better performance
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            
            return True
        except Exception as e:
            print(f"Error starting camera: {e}")
            return False
    
    def read_frame(self) -> Optional[np.ndarray]:
        """Read a single frame"""
        if not self.cap or not self.cap.isOpened():
            return None
        
        ret, frame = self.cap.read()
        if ret:
            return frame
        return None
    
    def stop(self):
        """Stop camera capture"""
        if self.cap:
            self.cap.release()
            self.cap = None
    
    def is_opened(self) -> bool:
        """Check if camera is opened"""
        return self.cap is not None and self.cap.isOpened()


