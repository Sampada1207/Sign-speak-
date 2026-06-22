import cv2
import numpy as np
import time
import threading
import queue
from collections import deque, Counter
from typing import List, Optional, Callable, Dict, Any
from dataclasses import dataclass, field
import json

@dataclass
class RealtimeSignPrediction:
    """Enhanced prediction for real-time processing"""
    sign_name: str
    confidence: float
    timestamp: float
    frame_id: int
    landmarks: List[List[float]] = field(default_factory=list)
    stability_score: float = 0.0  # How stable this prediction is over time

@dataclass
class SignSequence:
    """Represents a sequence of detected signs"""
    sequence: str = ""
    signs: List[RealtimeSignPrediction] = field(default_factory=list)
    last_updated: float = 0.0
    confidence_scores: List[float] = field(default_factory=list)

class TemporalSmoother:
    """Handles temporal smoothing and filtering of predictions"""
    
    def __init__(self, window_size: int = 10, confidence_threshold: float = 0.6):
        self.window_size = window_size
        self.confidence_threshold = confidence_threshold
        self.prediction_buffer = deque(maxlen=window_size)
        self.last_stable_sign = None
        self.stable_count = 0
        self.min_stable_frames = 5  # Minimum frames for a stable prediction
        
    def add_prediction(self, prediction: Optional[RealtimeSignPrediction]) -> Optional[str]:
        """Add a prediction and return smoothed result"""
        current_time = time.time()
        
        if prediction and prediction.confidence >= self.confidence_threshold:
            self.prediction_buffer.append({
                'sign': prediction.sign_name,
                'confidence': prediction.confidence,
                'timestamp': current_time
            })
        else:
            # Add None for no prediction
            self.prediction_buffer.append({
                'sign': None,
                'confidence': 0.0,
                'timestamp': current_time
            })
        
        return self._get_smoothed_prediction()
    
    def _get_smoothed_prediction(self) -> Optional[str]:
        """Get smoothed prediction using majority vote and stability"""
        if not self.prediction_buffer:
            return None
        
        # Get recent predictions (last 5 frames for stability)
        recent_predictions = list(self.prediction_buffer)[-5:]
        valid_predictions = [p['sign'] for p in recent_predictions if p['sign'] is not None]
        
        if not valid_predictions:
            self.last_stable_sign = None
            self.stable_count = 0
            return None
        
        # Use majority vote
        sign_counts = Counter(valid_predictions)
        most_common_sign, count = sign_counts.most_common(1)[0]
        
        # Check stability
        if most_common_sign == self.last_stable_sign:
            self.stable_count += 1
        else:
            self.last_stable_sign = most_common_sign
            self.stable_count = 1
        
        # Return sign only if it's stable enough
        if self.stable_count >= self.min_stable_frames and count >= 3:
            return most_common_sign
        
        return None

class RealtimeSignProcessor:
    """Professional real-time sign recognition processor"""
    
    def __init__(self, recognizer, confidence_threshold: float = 0.7):
        self.recognizer = recognizer
        self.confidence_threshold = confidence_threshold
        
        # Threading components
        self.frame_queue = queue.Queue(maxsize=5)
        self.result_queue = queue.Queue(maxsize=10)
        self.is_running = False
        self.processing_thread = None
        
        # Temporal smoothing
        self.smoother = TemporalSmoother(window_size=10, confidence_threshold=confidence_threshold)
        
        # Sequence management
        self.current_sequence = SignSequence()
        self.sequence_timeout = 3.0  # Reset sequence after 3 seconds of no activity
        self.last_sign_time = 0.0
        self.transition_delay = 0.8  # Minimum time between different signs
        
        # Performance tracking
        self.fps = 0.0
        self.frame_count = 0
        self.last_fps_time = time.time()
        
        # State management
        self.last_detected_sign = None
        self.last_detection_time = 0.0
        
    def start_processing(self):
        """Start the real-time processing"""
        if self.is_running:
            return
        
        self.is_running = True
        self.processing_thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.processing_thread.start()
        
    def stop_processing(self):
        """Stop the real-time processing"""
        self.is_running = False
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=1.0)
    
    def add_frame(self, frame: np.ndarray) -> bool:
        """Add a frame for processing"""
        try:
            frame_data = {
                'frame': frame,
                'timestamp': time.time(),
                'frame_id': self.frame_count
            }
            self.frame_queue.put_nowait(frame_data)
            self.frame_count += 1
            return True
        except queue.Full:
            return False
    
    def get_latest_result(self) -> Optional[Dict[str, Any]]:
        """Get the latest processing result"""
        try:
            return self.result_queue.get_nowait()
        except queue.Empty:
            return None
    
    def _processing_loop(self):
        """Main processing loop running in separate thread"""
        while self.is_running:
            try:
                # Get frame from queue
                frame_data = self.frame_queue.get(timeout=0.1)
                
                # Process frame
                result = self._process_frame(frame_data)
                
                # Add result to queue
                try:
                    self.result_queue.put_nowait(result)
                except queue.Full:
                    # Remove oldest result and add new one
                    try:
                        self.result_queue.get_nowait()
                        self.result_queue.put_nowait(result)
                    except queue.Empty:
                        pass
                
                # Update FPS
                self._update_fps()
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error in processing loop: {e}")
                continue
    
    def _process_frame(self, frame_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a single frame and return results"""
        frame = frame_data['frame']
        timestamp = frame_data['timestamp']
        frame_id = frame_data['frame_id']
        
        # Get predictions from recognizer
        predictions, annotated_frame = self.recognizer.predict_with_visualization(frame)
        
        # Find best prediction
        best_prediction = None
        if predictions:
            best_prediction = max(predictions, key=lambda x: x.confidence)
            
            # Create enhanced prediction
            realtime_prediction = RealtimeSignPrediction(
                sign_name=best_prediction.sign_name,
                confidence=best_prediction.confidence,
                timestamp=timestamp,
                frame_id=frame_id,
                landmarks=best_prediction.landmarks,
                stability_score=self._calculate_stability_score(best_prediction)
            )
        else:
            realtime_prediction = None
        
        # Apply temporal smoothing
        smoothed_sign = self.smoother.add_prediction(realtime_prediction)
        
        # Update sequence
        sequence_updated = self._update_sequence(smoothed_sign, timestamp)
        
        return {
            'frame': annotated_frame,
            'raw_prediction': realtime_prediction,
            'smoothed_sign': smoothed_sign,
            'sequence': self.current_sequence.sequence,
            'sequence_updated': sequence_updated,
            'fps': self.fps,
            'timestamp': timestamp,
            'frame_id': frame_id,
            'confidence': realtime_prediction.confidence if realtime_prediction else 0.0
        }
    
    def _calculate_stability_score(self, prediction) -> float:
        """Calculate how stable/reliable a prediction is"""
        base_score = prediction.confidence
        
        # Boost score if it matches recent predictions
        if prediction.sign_name == self.last_detected_sign:
            time_since_last = time.time() - self.last_detection_time
            if time_since_last < 1.0:  # Within 1 second
                base_score *= 1.2
        
        return min(1.0, base_score)
    
    def _update_sequence(self, smoothed_sign: Optional[str], timestamp: float) -> bool:
        """Update the sign sequence"""
        current_time = timestamp
        
        # Check for sequence timeout
        if current_time - self.last_sign_time > self.sequence_timeout:
            if self.current_sequence.sequence:
                # Reset sequence if too much time has passed
                self.current_sequence = SignSequence()
                return True
        
        # Add new sign to sequence
        if smoothed_sign and smoothed_sign != self.last_detected_sign:
            # Check minimum transition delay
            if current_time - self.last_detection_time >= self.transition_delay:
                # Add to sequence
                self.current_sequence.sequence += smoothed_sign
                self.current_sequence.last_updated = current_time
                
                # Update state
                self.last_detected_sign = smoothed_sign
                self.last_detection_time = current_time
                self.last_sign_time = current_time
                
                return True
        
        # Update last sign time if we detected something (even if not new)
        if smoothed_sign:
            self.last_sign_time = current_time
        
        return False
    
    def _update_fps(self):
        """Update FPS calculation"""
        current_time = time.time()
        if current_time - self.last_fps_time >= 1.0:
            self.fps = self.frame_count / (current_time - self.last_fps_time)
            self.frame_count = 0
            self.last_fps_time = current_time
    
    def reset_sequence(self):
        """Reset the current sequence"""
        self.current_sequence = SignSequence()
        self.last_detected_sign = None
        self.last_detection_time = 0.0
        self.last_sign_time = 0.0
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics"""
        return {
            'fps': self.fps,
            'is_running': self.is_running,
            'frame_queue_size': self.frame_queue.qsize(),
            'result_queue_size': self.result_queue.qsize(),
            'current_sequence': self.current_sequence.sequence,
            'sequence_length': len(self.current_sequence.sequence),
            'last_sign': self.last_detected_sign,
            'processing_active': self.is_running and self.processing_thread and self.processing_thread.is_alive()
        }

class WebcamCapture:
    """Professional webcam capture for real-time processing"""
    
    def __init__(self, camera_index: int = 0, width: int = 640, height: int = 480, fps: int = 30):
        self.camera_index = camera_index
        self.width = width
        self.height = height
        self.target_fps = fps
        
        self.cap = None
        self.is_running = False
        self.capture_thread = None
        self.frame_callback = None
        
    def start_capture(self, frame_callback: Callable[[np.ndarray], None]):
        """Start capturing frames"""
        if self.is_running:
            return False
        
        # Initialize camera
        self.cap = cv2.VideoCapture(self.camera_index)
        if not self.cap.isOpened():
            return False
        
        # Set camera properties
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.cap.set(cv2.CAP_PROP_FPS, self.target_fps)
        
        # Set callback and start thread
        self.frame_callback = frame_callback
        self.is_running = True
        self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.capture_thread.start()
        
        return True
    
    def stop_capture(self):
        """Stop capturing frames"""
        self.is_running = False
        if self.capture_thread and self.capture_thread.is_alive():
            self.capture_thread.join(timeout=1.0)
        
        if self.cap:
            self.cap.release()
            self.cap = None
    
    def _capture_loop(self):
        """Main capture loop"""
        frame_interval = 1.0 / self.target_fps
        last_frame_time = 0
        
        while self.is_running and self.cap and self.cap.isOpened():
            current_time = time.time()
            
            # Control frame rate
            if current_time - last_frame_time < frame_interval:
                time.sleep(0.001)  # Small sleep to prevent busy waiting
                continue
            
            ret, frame = self.cap.read()
            if ret and self.frame_callback:
                self.frame_callback(frame)
                last_frame_time = current_time
            else:
                time.sleep(0.01)  # Small delay if no frame
    
    def is_active(self) -> bool:
        """Check if capture is active"""
        return self.is_running and self.cap and self.cap.isOpened()


