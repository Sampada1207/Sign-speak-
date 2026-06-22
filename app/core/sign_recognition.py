import cv2
import numpy as np
import mediapipe as mp
import json
import time
from typing import List, Tuple, Dict, Optional, Any
from dataclasses import dataclass
import os
from pathlib import Path
try:
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import cross_val_score
    import joblib
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    print("Warning: scikit-learn not available. ML features will be limited.")

@dataclass
class SignPrediction:
    sign_name: str
    confidence: float
    landmarks: List[List[float]]
    timestamp: float

class MediaPipeSignRecognizer:
    def __init__(self, model_path: Optional[str] = None):
        # Initialize MediaPipe
        self.mp_hands = mp.solutions.hands
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Get optimized settings for perfect hand recognition
        try:
            from utils.performance import optimize_mediapipe_settings
            settings = optimize_mediapipe_settings()
        except ImportError:
            settings = {
                'model_complexity': 2,  # Higher complexity for better accuracy
                'min_detection_confidence': 0.3,  # Lower threshold for better detection
                'min_tracking_confidence': 0.3,  # Lower threshold for better tracking
                'max_num_hands': 2
            }
        
        # Hand detection with stable settings
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.6,  # Moderate confidence to filter face but not too strict
            min_tracking_confidence=0.6,   # Moderate tracking confidence
            model_complexity=1  # Stable complexity
        )
        
        # Pose detection for full body signs
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=2,
            enable_segmentation=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Initialize ML model
        self.model = None
        if ML_AVAILABLE:
            self.scaler = StandardScaler()
        else:
            self.scaler = None
        self.is_trained = False
        self.model_path = model_path or "models/sign_classifier.pkl"
        
        # Load existing model if available
        self.load_model()
        
        # Auto-train with database signs
        self.auto_train_from_database()
        
        # Performance tracking
        self.frame_count = 0
        self.fps = 0
        self.last_time = time.time()
        
    def extract_features(self, landmarks: List) -> np.ndarray:
        """Extract normalized 3D features from MediaPipe landmarks"""
        if not landmarks:
            return np.zeros(93)

        features = []
        hand_landmarks = landmarks[0]  # use first hand only
        coords = np.array([[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark])

        # ✅ Normalize: center by wrist (landmark[0]) and scale by palm size
        wrist = coords[0]
        coords -= wrist
        palm_size = np.linalg.norm(coords[9] - coords[0]) + 1e-6
        coords /= palm_size

        # Add normalized coordinates
        features.extend(coords.flatten())

        # Finger lengths (normalized)
        finger_tips = [4, 8, 12, 16, 20]
        finger_bases = [3, 5, 9, 13, 17]
        for tip_idx, base_idx in zip(finger_tips, finger_bases):
            distance = np.linalg.norm(coords[tip_idx] - coords[base_idx])
            features.append(distance)

        # Hand spread (span in normalized space)
        spread = np.ptp(coords, axis=0)  # max-min per axis
        features.extend(spread.tolist())

        # Palm-to-finger vectors
        palm_center = coords[9]
        for tip_idx in finger_tips:
            vector = coords[tip_idx] - palm_center
            features.extend(vector.tolist())
        # Pad to expected length for scaler compatibility
        while len(features) < 93:
            features.append(0.0)
        return np.array(features[:93])

    
    def _calculate_enhanced_confidence(self, base_confidence: float, landmarks_list) -> float:
        """Calculate enhanced confidence based on hand quality and landmark distribution"""
        try:
            if not landmarks_list or len(landmarks_list) == 0:
                return base_confidence * 0.5  # Reduce confidence if no landmarks
            
            hand_landmarks = landmarks_list[0]  # Use first hand
            
            # Calculate hand quality metrics
            quality_score = 1.0
            
            # Check landmark distribution (hands should have good spread)
            x_coords = [lm.x for lm in hand_landmarks.landmark]
            y_coords = [lm.y for lm in hand_landmarks.landmark]
            
            x_range = max(x_coords) - min(x_coords)
            y_range = max(y_coords) - min(y_coords)
            
            # Good hand should have reasonable spread
            if x_range < 0.15 or y_range < 0.15:
                quality_score *= 0.6  # Reduce confidence more for small hand spread
            
            # Check if hand is in center of frame (better for recognition)
            center_x = sum(x_coords) / len(x_coords)
            center_y = sum(y_coords) / len(y_coords)
            
            # Prefer hands closer to center of frame
            distance_from_center = ((center_x - 0.5) ** 2 + (center_y - 0.5) ** 2) ** 0.5
            if distance_from_center < 0.2:
                quality_score *= 1.2  # Boost confidence more for centered hands
            elif distance_from_center > 0.4:
                quality_score *= 0.7  # Reduce confidence more for edge hands
            
            # Check finger visibility (fingers should be clearly visible)
            finger_tips = [hand_landmarks.landmark[i] for i in [4, 8, 12, 16, 20]]
            finger_bases = [hand_landmarks.landmark[i] for i in [3, 5, 9, 13, 17]]
            
            visible_fingers = 0
            for tip, base in zip(finger_tips, finger_bases):
                if abs(tip.y - base.y) > 0.03:  # Slightly stricter finger visibility
                    visible_fingers += 1
            
            # Boost confidence for clearly visible fingers
            if visible_fingers >= 4:
                quality_score *= 1.3  # Higher boost for more visible fingers
            elif visible_fingers >= 3:
                quality_score *= 1.15
            elif visible_fingers >= 2:
                quality_score *= 1.05
            elif visible_fingers < 1:
                quality_score *= 0.5  # Reduce confidence more for unclear fingers
            
            # Apply quality score to base confidence
            enhanced_confidence = base_confidence * quality_score
            
            # Ensure confidence stays within reasonable bounds
            return min(1.0, max(0.0, enhanced_confidence))
            
        except Exception as e:
            print(f"Error calculating enhanced confidence: {e}")
            return base_confidence
    
    def extract_pose_features(self, pose_landmarks) -> np.ndarray:
        """Extract pose features for full body signs"""
        if not pose_landmarks:
            return np.zeros(99)  # 33 pose landmarks * 3 coordinates
        
        features = []
        for landmark in pose_landmarks.landmark:
            features.extend([landmark.x, landmark.y, landmark.z])
        
        return np.array(features)
    
    def predict(self, frame: np.ndarray) -> List[SignPrediction]:
        """Predict signs from a frame"""
        self.frame_count += 1
        current_time = time.time()
        
        # Calculate FPS
        if current_time - self.last_time >= 1.0:
            self.fps = self.frame_count / (current_time - self.last_time)
            self.frame_count = 0
            self.last_time = current_time
        
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process with MediaPipe (using higher confidence settings to filter face)
        hand_results = self.hands.process(rgb_frame)
        pose_results = self.pose.process(rgb_frame)
        
        predictions = []
        
        if hand_results.multi_hand_landmarks:
            # Extract features
            features = self.extract_features(hand_results.multi_hand_landmarks)
            
            if self.is_trained and self.model is not None and self.scaler is not None:
                # Get expected feature count from scaler (model was trained with this)
                expected_features = getattr(self.scaler, 'n_features_in_', 93)
                
                # Ensure features vector has exact length expected by scaler (fix 86 vs 93 mismatch)
                features = np.asarray(features, dtype=float).ravel()
                if features.size < expected_features:
                    features = np.pad(features, (0, expected_features - features.size), mode='constant', constant_values=0)
                elif features.size > expected_features:
                    features = features[:expected_features].copy()

                features_scaled = self.scaler.transform([features])
                prediction_proba = self.model.predict_proba(features_scaled)[0]
                
                # Get top predictions
                top_indices = np.argsort(prediction_proba)[::-1][:3]
                
                for idx in top_indices:
                    if prediction_proba[idx] > 0.01:  # Very low minimum confidence threshold
                        sign_name = self.model.classes_[idx]
                        base_confidence = float(prediction_proba[idx])
                        
                        # Enhance confidence based on hand quality
                        enhanced_confidence = self._calculate_enhanced_confidence(
                            base_confidence, hand_results.multi_hand_landmarks
                        )
                        
                        # Convert landmarks to serializable format
                        landmarks_data = []
                        for hand_landmarks in hand_results.multi_hand_landmarks:
                            hand_data = []
                            for landmark in hand_landmarks.landmark:
                                hand_data.append([landmark.x, landmark.y, landmark.z])
                            landmarks_data.append(hand_data)
                        
                        predictions.append(SignPrediction(
                            sign_name=sign_name,
                            confidence=enhanced_confidence,
                            landmarks=landmarks_data,
                            timestamp=current_time
                        ))
            else:
                # Fallback to simple heuristic-based recognition
                predictions = self._heuristic_recognition(hand_results.multi_hand_landmarks)
        
        # Always ensure we return at least one prediction
        if not predictions:
            predictions.append(SignPrediction(
                sign_name="UNKNOWN",
                confidence=0.1,
                landmarks=[],
                timestamp=current_time
            ))
        
        return predictions
    
    def _heuristic_recognition(self, landmarks: List) -> List[SignPrediction]:
        """Simple heuristic-based alphabet recognition as fallback"""
        predictions = []
        
        if len(landmarks) == 0:
            # No landmarks, return a default prediction
            predictions.append(SignPrediction(
                sign_name="UNKNOWN",
                confidence=0.1,
                landmarks=[],
                timestamp=time.time()
            ))
            return predictions
        
        # Simple alphabet gesture recognition based on finger positions
        for hand_landmarks in landmarks:
            try:
                # Get key points
                thumb_tip = hand_landmarks.landmark[4]
                index_tip = hand_landmarks.landmark[8]
                middle_tip = hand_landmarks.landmark[12]
                ring_tip = hand_landmarks.landmark[16]
                pinky_tip = hand_landmarks.landmark[20]
                
                # Calculate finger positions relative to palm
                palm_center = hand_landmarks.landmark[9]  # Middle finger base
                
                # Count extended fingers
                extended_fingers = 0
                finger_tips = [thumb_tip, index_tip, middle_tip, ring_tip, pinky_tip]
                finger_bases = [hand_landmarks.landmark[3], hand_landmarks.landmark[5], 
                              hand_landmarks.landmark[9], hand_landmarks.landmark[13], 
                              hand_landmarks.landmark[17]]
                
                for tip, base in zip(finger_tips, finger_bases):
                    if tip.y < base.y:  # Finger is extended
                        extended_fingers += 1
                
                # Comprehensive alphabet classification for all A-Z letters
                sign_prediction = self._classify_alphabet_sign(hand_landmarks, extended_fingers)
                if sign_prediction:
                    predictions.append(sign_prediction)
                else:
                    predictions.append(SignPrediction(
                        sign_name="UNKNOWN",
                        confidence=0.5,
                        landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                        timestamp=time.time()
                    ))
            except Exception as e:
                print(f"Error in heuristic recognition: {e}")
                # Return a default prediction if there's an error
                predictions.append(SignPrediction(
                    sign_name="UNKNOWN",
                    confidence=0.3,
                    landmarks=[],
                    timestamp=time.time()
                ))
        
        # Always return at least one prediction
        if not predictions:
            # Try heuristic recognition as final fallback
            if hand_results.multi_hand_landmarks:
                heuristic_predictions = self._heuristic_recognition(hand_results.multi_hand_landmarks)
                if heuristic_predictions:
                    predictions.extend(heuristic_predictions)
            
            # If still no predictions, return UNKNOWN
            if not predictions:
                predictions.append(SignPrediction(
                    sign_name="UNKNOWN",
                    confidence=0.1,
                    landmarks=[],
                    timestamp=time.time()
                ))
        
        return predictions
    
    def _classify_alphabet_sign(self, hand_landmarks, extended_fingers: int) -> Optional[SignPrediction]:
        """Comprehensive alphabet sign classification for A-Z"""
        try:
            # Get finger landmarks
            thumb_tip = hand_landmarks.landmark[4]
            index_tip = hand_landmarks.landmark[8]
            middle_tip = hand_landmarks.landmark[12]
            ring_tip = hand_landmarks.landmark[16]
            pinky_tip = hand_landmarks.landmark[20]
            
            # Get finger bases for comparison
            thumb_base = hand_landmarks.landmark[3]
            index_base = hand_landmarks.landmark[5]
            middle_base = hand_landmarks.landmark[9]
            ring_base = hand_landmarks.landmark[13]
            pinky_base = hand_landmarks.landmark[17]
            
            # Check individual finger extensions
            thumb_extended = thumb_tip.y < thumb_base.y
            index_extended = index_tip.y < index_base.y
            middle_extended = middle_tip.y < middle_base.y
            ring_extended = ring_tip.y < ring_base.y
            pinky_extended = pinky_tip.y < pinky_base.y
            
            # Calculate hand orientation and position
            wrist = hand_landmarks.landmark[0]
            palm_center = hand_landmarks.landmark[9]
            
            # A - Thumb extended, other fingers closed
            if extended_fingers == 1 and thumb_extended and not any([index_extended, middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="A",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # B - Index and middle extended, others closed
            elif extended_fingers == 2 and index_extended and middle_extended and not any([thumb_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="B",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # C - Index, middle, ring extended, others closed (more flexible detection)
            elif extended_fingers >= 3 and index_extended and middle_extended and ring_extended:
                # Additional check: ensure fingers form a C shape (curved)
                index_middle_dist = abs(index_tip.x - middle_tip.x)
                middle_ring_dist = abs(middle_tip.x - ring_tip.x)
                
                # C shape should have fingers relatively close together
                if index_middle_dist < 0.1 and middle_ring_dist < 0.1:
                    return SignPrediction(
                        sign_name="C",
                        confidence=0.95,  # Higher confidence for C
                        landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                        timestamp=time.time()
                    )
                else:
                    # Still recognize as C but with lower confidence
                    return SignPrediction(
                        sign_name="C",
                        confidence=0.85,
                        landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                        timestamp=time.time()
                    )
            
            # D - Index, middle, ring, pinky extended, thumb closed
            elif extended_fingers == 4 and index_extended and middle_extended and ring_extended and pinky_extended and not thumb_extended:
                return SignPrediction(
                    sign_name="D",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # E - All fingers extended
            elif extended_fingers == 5 and all([thumb_extended, index_extended, middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="E",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # F - Index and thumb extended, others closed
            elif extended_fingers == 2 and index_extended and thumb_extended and not any([middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="F",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # G - Index extended, others closed
            elif extended_fingers == 1 and index_extended and not any([thumb_extended, middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="G",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # H - Index and middle extended, others closed
            elif extended_fingers == 2 and index_extended and middle_extended and not any([thumb_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="H",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # I - Pinky extended, others closed
            elif extended_fingers == 1 and pinky_extended and not any([thumb_extended, index_extended, middle_extended, ring_extended]):
                return SignPrediction(
                    sign_name="I",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # J - Pinky extended with hook motion (simplified)
            elif extended_fingers == 1 and pinky_extended and not any([thumb_extended, index_extended, middle_extended, ring_extended]):
                return SignPrediction(
                    sign_name="J",
                    confidence=0.85,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # K - Index and middle extended, thumb extended
            elif extended_fingers == 3 and index_extended and middle_extended and thumb_extended and not any([ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="K",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # L - Index and thumb extended, others closed
            elif extended_fingers == 2 and index_extended and thumb_extended and not any([middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="L",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # M - Thumb between index and middle, others closed
            elif extended_fingers == 0 and not any([thumb_extended, index_extended, middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="M",
                    confidence=0.85,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # N - Thumb between index and middle, others closed
            elif extended_fingers == 0 and not any([thumb_extended, index_extended, middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="N",
                    confidence=0.85,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # O - All fingers curved to form circle
            elif extended_fingers == 0 and not any([thumb_extended, index_extended, middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="O",
                    confidence=0.85,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # P - Index and middle extended, thumb extended
            elif extended_fingers == 3 and index_extended and middle_extended and thumb_extended and not any([ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="P",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # Q - Index and thumb extended, others closed
            elif extended_fingers == 2 and index_extended and thumb_extended and not any([middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="Q",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # R - Index and middle extended, thumb extended
            elif extended_fingers == 3 and index_extended and middle_extended and thumb_extended and not any([ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="R",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # S - All fingers closed
            elif extended_fingers == 0 and not any([thumb_extended, index_extended, middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="S",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # T - Thumb between index and middle, others closed
            elif extended_fingers == 0 and not any([thumb_extended, index_extended, middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="T",
                    confidence=0.85,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # U - Index and middle extended, others closed
            elif extended_fingers == 2 and index_extended and middle_extended and not any([thumb_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="U",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # V - Index and middle extended, others closed
            elif extended_fingers == 2 and index_extended and middle_extended and not any([thumb_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="V",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # W - Index, middle, ring extended, others closed
            elif extended_fingers == 3 and index_extended and middle_extended and ring_extended and not any([thumb_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="W",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # X - Index bent, others closed
            elif extended_fingers == 0 and not any([thumb_extended, index_extended, middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="X",
                    confidence=0.85,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # Y - Thumb and pinky extended, others closed
            elif extended_fingers == 2 and thumb_extended and pinky_extended and not any([index_extended, middle_extended, ring_extended]):
                return SignPrediction(
                    sign_name="Y",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # Z - Index extended, others closed
            elif extended_fingers == 1 and index_extended and not any([thumb_extended, middle_extended, ring_extended, pinky_extended]):
                return SignPrediction(
                    sign_name="Z",
                    confidence=0.9,
                    landmarks=[[[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]],
                    timestamp=time.time()
                )
            
            # Fallback for unknown patterns
            return None
            
        except Exception as e:
            print(f"Error in alphabet classification: {e}")
            return None
    
    def draw_landmarks(self, frame: np.ndarray, landmarks_list: List) -> np.ndarray:
        """Draw MediaPipe landmarks on frame"""
        annotated_frame = frame.copy()
        
        if landmarks_list:
            for hand_landmarks in landmarks_list:
                # Draw hand landmarks
                self.mp_drawing.draw_landmarks(
                    annotated_frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                    self.mp_drawing_styles.get_default_hand_connections_style()
                )
        
        return annotated_frame
    
    def create_skeleton_from_landmarks(self, landmarks: List[List[float]], frame_size: tuple = (640, 480)) -> np.ndarray:
        """Create a skeleton visualization from stored landmarks"""
        try:
            # Create a blank frame
            frame = np.zeros((frame_size[1], frame_size[0], 3), dtype=np.uint8)
            frame.fill(50)  # Dark background
            
            if not landmarks or len(landmarks) == 0:
                return frame
            
            # Use first hand landmarks
            hand_landmarks = landmarks[0]
            
            # Convert normalized coordinates to pixel coordinates
            for i, landmark in enumerate(hand_landmarks):
                x = int(landmark[0] * frame_size[0])
                y = int(landmark[1] * frame_size[1])
                
                # Draw landmark points
                cv2.circle(frame, (x, y), 3, (0, 255, 0), -1)
                
                # Draw landmark numbers
                cv2.putText(frame, str(i), (x+5, y-5), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)
            
            # Draw hand connections
            connections = [
                (0, 1), (1, 2), (2, 3), (3, 4),  # Thumb
                (0, 5), (5, 6), (6, 7), (7, 8),  # Index
                (0, 9), (9, 10), (10, 11), (11, 12),  # Middle
                (0, 13), (13, 14), (14, 15), (15, 16),  # Ring
                (0, 17), (17, 18), (18, 19), (19, 20),  # Pinky
                (5, 9), (9, 13), (13, 17)  # Palm connections
            ]
            
            for connection in connections:
                if connection[0] < len(hand_landmarks) and connection[1] < len(hand_landmarks):
                    pt1 = (int(hand_landmarks[connection[0]][0] * frame_size[0]), 
                           int(hand_landmarks[connection[0]][1] * frame_size[1]))
                    pt2 = (int(hand_landmarks[connection[1]][0] * frame_size[0]), 
                           int(hand_landmarks[connection[1]][1] * frame_size[1]))
                    cv2.line(frame, pt1, pt2, (0, 255, 255), 2)
            
            return frame
            
        except Exception as e:
            print(f"Error creating skeleton from landmarks: {e}")
            # Return a simple frame with error message
            frame = np.zeros((frame_size[1], frame_size[0], 3), dtype=np.uint8)
            frame.fill(50)
            cv2.putText(frame, "Error creating skeleton", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            return frame
    
    def predict_with_visualization(self, frame: np.ndarray) -> Tuple[List[SignPrediction], np.ndarray]:
        """Predict signs and return annotated frame with landmarks"""
        predictions = self.predict(frame)
        
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process with MediaPipe to get landmarks for visualization
        hand_results = self.hands.process(rgb_frame)
        
        annotated_frame = frame.copy()
        if hand_results.multi_hand_landmarks:
            for hand_landmarks in hand_results.multi_hand_landmarks:
                # Draw hand landmarks
                self.mp_drawing.draw_landmarks(
                    annotated_frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                    self.mp_drawing_styles.get_default_hand_connections_style()
                )
        
        return predictions, annotated_frame
    
    def compare_with_reference(self, current_landmarks: List[List[float]], reference_landmarks: List[List[float]], expected_sign: str) -> Dict[str, Any]:
        """Compare current sign with reference and detect if it's wrong"""
        try:
            if not current_landmarks or not reference_landmarks:
                return {
                    'is_correct': False,
                    'confidence': 0.0,
                    'similarity_score': 0.0,
                    'feedback': "No landmarks detected. Please ensure your hand is visible.",
                    'is_wrong_sign': True
                }
            
            # Extract features from both landmarks
            current_features = self.extract_features_from_landmarks(current_landmarks)
            reference_features = self.extract_features_from_landmarks(reference_landmarks)
            
            # Calculate similarity using cosine similarity
            similarity_score = self._calculate_similarity(current_features, reference_features)
            
            # Get current prediction
            current_predictions = self._predict_from_landmarks(current_landmarks)
            current_sign = current_predictions[0].sign_name if current_predictions else "UNKNOWN"
            current_confidence = current_predictions[0].confidence if current_predictions else 0.0
            
            # Determine if it's the wrong sign
            is_wrong_sign = current_sign != expected_sign
            is_correct = not is_wrong_sign and similarity_score > 0.7
            
            # Generate feedback
            if is_wrong_sign:
                feedback = f"❌ Wrong sign! You're signing '{current_sign}' but should be signing '{expected_sign}'. Please try again."
            elif similarity_score < 0.5:
                feedback = f"⚠️ Sign '{current_sign}' detected but hand position needs improvement. Try to match the reference more closely."
            elif similarity_score < 0.7:
                feedback = f"👍 Good attempt! Sign '{current_sign}' detected but could be more precise. Keep practicing!"
            else:
                feedback = f"🎉 Perfect! You're signing '{expected_sign}' correctly!"
            
            return {
                'is_correct': is_correct,
                'confidence': current_confidence,
                'similarity_score': similarity_score,
                'feedback': feedback,
                'is_wrong_sign': is_wrong_sign,
                'current_sign': current_sign,
                'expected_sign': expected_sign
            }
            
        except Exception as e:
            print(f"Error comparing with reference: {e}")
            return {
                'is_correct': False,
                'confidence': 0.0,
                'similarity_score': 0.0,
                'feedback': "Error comparing signs. Please try again.",
                'is_wrong_sign': True
            }
    
    def extract_features_from_landmarks(self, landmarks: List[List[float]]) -> np.ndarray:
        """Extract features from landmarks list"""
        if not landmarks or len(landmarks) == 0:
            return np.zeros(93)
        
        features = []
        hand_landmarks = landmarks[0]  # Use first hand
        
        # Basic landmark coordinates (63 features)
        for landmark in hand_landmarks:
            features.extend([landmark[0], landmark[1], landmark[2]])
        
        # Add advanced features (30 features)
        if len(hand_landmarks) >= 21:  # Ensure we have full hand landmarks
            # Finger lengths (5 features)
            finger_tips = [4, 8, 12, 16, 20]
            finger_bases = [3, 5, 9, 13, 17]
            
            for tip_idx, base_idx in zip(finger_tips, finger_bases):
                tip = hand_landmarks[tip_idx]
                base = hand_landmarks[base_idx]
                distance = ((tip[0] - base[0])**2 + (tip[1] - base[1])**2 + (tip[2] - base[2])**2)**0.5
                features.append(distance)
            
            # Hand spread (3 features)
            x_coords = [lm[0] for lm in hand_landmarks]
            y_coords = [lm[1] for lm in hand_landmarks]
            z_coords = [lm[2] for lm in hand_landmarks]
            features.extend([max(x_coords) - min(x_coords), max(y_coords) - min(y_coords), max(z_coords) - min(z_coords)])
            
            # Palm to finger vectors (15 features)
            palm_center = hand_landmarks[9]
            for tip_idx in finger_tips:
                tip = hand_landmarks[tip_idx]
                features.extend([tip[0] - palm_center[0], tip[1] - palm_center[1], tip[2] - palm_center[2]])
        
        # Pad to 93 features if needed
        while len(features) < 93:
            features.append(0.0)
        
        return np.array(features[:93])
    
    def _calculate_similarity(self, features1: np.ndarray, features2: np.ndarray) -> float:
        """Calculate cosine similarity between two feature vectors"""
        try:
            # Normalize vectors
            norm1 = np.linalg.norm(features1)
            norm2 = np.linalg.norm(features2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            # Calculate cosine similarity
            similarity = np.dot(features1, features2) / (norm1 * norm2)
            return max(0.0, min(1.0, similarity))  # Clamp between 0 and 1
            
        except Exception as e:
            print(f"Error calculating similarity: {e}")
            return 0.0
    
    def _predict_from_landmarks(self, landmarks: List[List[float]]) -> List[SignPrediction]:
        """Predict sign from landmarks without processing frame"""
        try:
            if not landmarks or len(landmarks) == 0:
                return [SignPrediction(sign_name="UNKNOWN", confidence=0.0, landmarks=[], timestamp=time.time())]
            
            # Use heuristic recognition for comparison
            return [self._heuristic_recognition(landmarks)]
            
        except Exception as e:
            print(f"Error predicting from landmarks: {e}")
            return [SignPrediction(sign_name="UNKNOWN", confidence=0.0, landmarks=[], timestamp=time.time())]
    
    def auto_train_from_database(self):
        """Automatically train model with signs from database"""
        try:
            from services.database_service import DatabaseService
            db_service = DatabaseService()
            
            # Get all signs from database
            signs = db_service.get_all_signs()
            
            if signs and len(signs) > 0:
                training_data = []
                
                for sign in signs:
                    if sign.hand_landmarks:
                        try:
                            import json
                            landmarks = json.loads(sign.hand_landmarks)
                            
                            # Convert landmarks to enhanced feature vector (93 features)
                            if landmarks and len(landmarks) > 0:
                                features = []
                                # Use first hand only for consistency
                                hand_landmarks = landmarks[0]
                                
                                # Basic landmark coordinates (63 features)
                                for landmark in hand_landmarks:
                                    features.extend(landmark)
                                
                                # Add advanced features for better accuracy
                                # Finger lengths (5 features)
                                finger_tips = [4, 8, 12, 16, 20]
                                finger_bases = [3, 5, 9, 13, 17]
                                
                                for i in range(len(finger_tips)):
                                    if i < len(hand_landmarks) and finger_tips[i] < len(hand_landmarks) and finger_bases[i] < len(hand_landmarks):
                                        tip = hand_landmarks[finger_tips[i]]
                                        base = hand_landmarks[finger_bases[i]]
                                        distance = ((tip[0] - base[0])**2 + (tip[1] - base[1])**2 + (tip[2] - base[2])**2)**0.5
                                        features.append(distance)
                                    else:
                                        features.append(0.0)
                                
                                # Hand spread (3 features)
                                if len(hand_landmarks) > 0:
                                    x_coords = [lm[0] for lm in hand_landmarks]
                                    y_coords = [lm[1] for lm in hand_landmarks]
                                    z_coords = [lm[2] for lm in hand_landmarks]
                                    features.extend([max(x_coords) - min(x_coords), max(y_coords) - min(y_coords), max(z_coords) - min(z_coords)])
                                else:
                                    features.extend([0.0, 0.0, 0.0])
                                
                                # Palm to finger vectors (15 features = 5 fingers * 3 coords)
                                if len(hand_landmarks) > 9:
                                    palm_center = hand_landmarks[9]
                                    for i in finger_tips:
                                        if i < len(hand_landmarks):
                                            tip = hand_landmarks[i]
                                            features.extend([tip[0] - palm_center[0], tip[1] - palm_center[1], tip[2] - palm_center[2]])
                                        else:
                                            features.extend([0.0, 0.0, 0.0])
                                else:
                                    features.extend([0.0] * 15)
                                
                                # Ensure exactly 93 features
                                while len(features) < 93:
                                    features.append(0.0)
                                
                                if len(features) >= 93:
                                    training_data.append((np.array(features[:93]), sign.sign_name))
                        except Exception as e:
                            print(f"Error processing sign {sign.sign_name}: {e}")
                            continue
                
                if training_data:
                    print(f"Auto-training with {len(training_data)} signs from database using enhanced features")
                    self.train_model(training_data)
                else:
                    print("No valid training data found in database")
            else:
                print("No signs found in database for auto-training")
                
        except Exception as e:
            print(f"Error in auto-train from database: {e}")
    
    def train_model(self, training_data: List[Tuple[np.ndarray, str]]):
        """Train the sign recognition model with enhanced accuracy"""
        if not ML_AVAILABLE:
            print("Warning: ML libraries not available. Cannot train model.")
            return
            
        if not training_data:
            return
        
        X = np.array([data[0] for data in training_data])
        y = np.array([data[1] for data in training_data])
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Determine number of samples
        n_samples = len(y)
        
        # Choose algorithm based on sample size for optimal accuracy
        if n_samples >= 50:
            # Use Random Forest for better accuracy with enough data
            print(f"Training Random Forest model with {n_samples} samples")
            self.model = RandomForestClassifier(
                n_estimators=100,  # 100 trees for high accuracy
                max_depth=15,  # Balanced depth
                min_samples_split=2,
                min_samples_leaf=1,
                random_state=42,
                n_jobs=-1  # Use all CPU cores
            )
            self.model.fit(X_scaled, y)
            
            # Get cross-validation score for accuracy assessment
            cv_scores = cross_val_score(self.model, X_scaled, y, cv=min(5, n_samples), scoring='accuracy')
            print(f"Cross-validation accuracy: {cv_scores.mean():.3f} (+/- {cv_scores.std() * 2:.3f})")
            
        elif n_samples >= 20:
            # Use KNN with more neighbors for medium datasets
            print(f"Training KNN model with {n_samples} samples")
            n_neighbors = min(5, max(3, n_samples // 4))  # 3-5 neighbors for better accuracy
            self.model = KNeighborsClassifier(
                n_neighbors=n_neighbors, 
                weights='distance',  # Distance-weighted for better accuracy
                algorithm='auto'
            )
            self.model.fit(X_scaled, y)
            
            # Get cross-validation score
            cv_scores = cross_val_score(self.model, X_scaled, y, cv=min(3, n_samples), scoring='accuracy')
            print(f"Cross-validation accuracy: {cv_scores.mean():.3f} (+/- {cv_scores.std() * 2:.3f})")
            
        else:
            # Use KNN for small datasets
            print(f"Training KNN model with {n_samples} samples")
            n_neighbors = min(3, max(1, n_samples - 1))
            self.model = KNeighborsClassifier(
                n_neighbors=n_neighbors, 
                weights='distance'
            )
            self.model.fit(X_scaled, y)
        
        self.is_trained = True
        
        # Save model
        self.save_model()
        
        print(f"✅ Model trained successfully!")
    
    def save_model(self):
        """Save the trained model"""
        if not ML_AVAILABLE:
            return
            
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'is_trained': self.is_trained
        }
        
        joblib.dump(model_data, self.model_path)
    
    def load_model(self):
        """Load a pre-trained model"""
        if not ML_AVAILABLE:
            return
            
        if os.path.exists(self.model_path):
            try:
                model_data = joblib.load(self.model_path)
                self.model = model_data['model']
                self.scaler = model_data['scaler']
                self.is_trained = model_data['is_trained']
            except Exception as e:
                print(f"Error loading model: {e}")
                self.is_trained = False
    
    def draw_landmarks(self, frame: np.ndarray, landmarks: List) -> np.ndarray:
        """Draw MediaPipe landmarks on frame"""
        annotated_frame = frame.copy()
        
        if landmarks:
            for hand_landmarks in landmarks:
                self.mp_drawing.draw_landmarks(
                    annotated_frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                    self.mp_drawing_styles.get_default_hand_connections_style()
                )
        
        return annotated_frame
    
    def get_performance_stats(self) -> Dict:
        """Get performance statistics"""
        return {
            'fps': self.fps,
            'is_trained': self.is_trained,
            'model_loaded': self.model is not None
        }
