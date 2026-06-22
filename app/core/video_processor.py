import cv2
import numpy as np
import threading
import queue
import time
from typing import Callable, Optional, Tuple
from dataclasses import dataclass

# Optional streamlit import for error handling
try:
    import streamlit as st
except ImportError:
    st = None

@dataclass
class VideoFrame:
    frame: np.ndarray
    timestamp: float
    frame_id: int

class RealTimeVideoProcessor:
    def __init__(self, 
                 frame_callback: Optional[Callable] = None,
                 target_fps: int = 30,
                 buffer_size: int = 5):
        # Get optimized settings
        try:
            from utils.performance import optimize_video_settings
            settings = optimize_video_settings()
            self.target_fps = settings['target_fps']
            self.buffer_size = settings['buffer_size']
        except ImportError:
            self.target_fps = target_fps
            self.buffer_size = buffer_size
        
        self.frame_callback = frame_callback
        self.frame_interval = 1.0 / self.target_fps
        
        # Threading
        self.capture_thread = None
        self.processing_thread = None
        self.frame_queue = queue.Queue(maxsize=buffer_size)
        self.result_queue = queue.Queue(maxsize=buffer_size)
        
        # State
        self.is_running = False
        self.cap = None
        self.frame_count = 0
        self.last_frame_time = 0
        
        # Performance tracking
        self.actual_fps = 0
        self.processing_time = 0
        self.dropped_frames = 0
        
    def start_camera(self, camera_index: int = 0, width: int = 640, height: int = 480):
        """Start camera capture"""
        try:
            self.cap = cv2.VideoCapture(camera_index)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            self.cap.set(cv2.CAP_PROP_FPS, self.target_fps)
            
            if not self.cap.isOpened():
                raise Exception(f"Could not open camera {camera_index}")
            
            self.is_running = True
            
            # Start threads
            self.capture_thread = threading.Thread(target=self._capture_frames, daemon=True)
            self.processing_thread = threading.Thread(target=self._process_frames, daemon=True)
            
            self.capture_thread.start()
            self.processing_thread.start()
            
            return True
            
        except Exception as e:
            if st:
                st.error(f"Error starting camera: {e}")
            else:
                print(f"Error starting camera: {e}")
            return False
    
    def stop_camera(self):
        """Stop camera capture"""
        self.is_running = False
        
        if self.capture_thread and self.capture_thread.is_alive():
            self.capture_thread.join(timeout=1.0)
        
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=1.0)
        
        if self.cap:
            self.cap.release()
        
        # Clear queues
        while not self.frame_queue.empty():
            try:
                self.frame_queue.get_nowait()
            except queue.Empty:
                break
        
        while not self.result_queue.empty():
            try:
                self.result_queue.get_nowait()
            except queue.Empty:
                break
    
    def _capture_frames(self):
        """Capture frames from camera in separate thread"""
        while self.is_running and self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            
            if not ret:
                time.sleep(0.01)
                continue
            
            current_time = time.time()
            
            # Frame rate control
            if current_time - self.last_frame_time < self.frame_interval:
                continue
            
            self.last_frame_time = current_time
            self.frame_count += 1
            
            # Create frame object
            video_frame = VideoFrame(
                frame=frame.copy(),
                timestamp=current_time,
                frame_id=self.frame_count
            )
            
            # Add to queue (drop old frames if queue is full)
            try:
                self.frame_queue.put_nowait(video_frame)
            except queue.Full:
                self.dropped_frames += 1
                # Remove oldest frame and add new one
                try:
                    self.frame_queue.get_nowait()
                    self.frame_queue.put_nowait(video_frame)
                except queue.Empty:
                    pass
    
    def _process_frames(self):
        """Process frames in separate thread"""
        while self.is_running:
            try:
                # Get frame from queue
                video_frame = self.frame_queue.get(timeout=0.1)
                
                start_time = time.time()
                
                # Process frame
                if self.frame_callback:
                    result = self.frame_callback(video_frame.frame)
                    
                    # Add result to queue
                    try:
                        self.result_queue.put_nowait({
                            'frame': video_frame.frame,
                            'result': result,
                            'timestamp': video_frame.timestamp,
                            'frame_id': video_frame.frame_id
                        })
                    except queue.Full:
                        # Drop oldest result
                        try:
                            self.result_queue.get_nowait()
                            self.result_queue.put_nowait({
                                'frame': video_frame.frame,
                                'result': result,
                                'timestamp': video_frame.timestamp,
                                'frame_id': video_frame.frame_id
                            })
                        except queue.Empty:
                            pass
                
                # Update performance metrics
                self.processing_time = time.time() - start_time
                
                # Calculate actual FPS
                if self.frame_count % 30 == 0:  # Update every 30 frames
                    self.actual_fps = 1.0 / (time.time() - self.last_frame_time) if self.last_frame_time > 0 else 0
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error processing frame: {e}")
                continue
    
    def get_latest_result(self) -> Optional[dict]:
        """Get the latest processing result"""
        try:
            return self.result_queue.get_nowait()
        except queue.Empty:
            return None
    
    def get_performance_stats(self) -> dict:
        """Get performance statistics"""
        return {
            'actual_fps': self.actual_fps,
            'target_fps': self.target_fps,
            'processing_time': self.processing_time,
            'dropped_frames': self.dropped_frames,
            'frame_count': self.frame_count,
            'queue_size': self.frame_queue.qsize(),
            'result_queue_size': self.result_queue.qsize()
        }
    
    def is_camera_active(self) -> bool:
        """Check if camera is active"""
        return self.is_running and self.cap and self.cap.isOpened()

class StreamlitVideoDisplay:
    """Helper class for displaying video in Streamlit"""
    
    def __init__(self, placeholder):
        self.placeholder = placeholder
        self.last_frame = None
    
    def update_display(self, frame: np.ndarray, annotations: Optional[dict] = None):
        """Update the video display in Streamlit"""
        if frame is None:
            return
        
        # Convert BGR to RGB for display
        display_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Add annotations if provided
        if annotations:
            display_frame = self._add_annotations(display_frame, annotations)
        
        # Update placeholder
        self.placeholder.image(display_frame, channels="RGB", use_container_width=True)
        self.last_frame = display_frame
    
    def _add_annotations(self, frame: np.ndarray, annotations: dict) -> np.ndarray:
        """Add text annotations to frame"""
        annotated_frame = frame.copy()
        
        # Add FPS counter
        if 'fps' in annotations:
            cv2.putText(annotated_frame, f"FPS: {annotations['fps']:.1f}", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        # Add sign predictions
        if 'predictions' in annotations and annotations['predictions']:
            y_offset = 60
            for i, pred in enumerate(annotations['predictions'][:3]):
                text = f"{pred.sign_name}: {pred.confidence:.2f}"
                cv2.putText(annotated_frame, text, (10, y_offset + i * 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        return annotated_frame
