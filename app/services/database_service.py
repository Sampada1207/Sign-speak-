from sqlalchemy.orm import Session
from database.models import SignData, UserSession, ModelPerformance, engine, SessionLocal
from typing import List, Optional, Dict, Any
import json
import base64
from datetime import datetime
import numpy as np
from PIL import Image
import io

class DatabaseService:
    def __init__(self):
        self.engine = engine
        self.SessionLocal = SessionLocal
    
    def get_session(self) -> Session:
        """Get database session"""
        return self.SessionLocal()
    
    def create_tables(self):
        """Create all database tables"""
        from database.models import Base
        Base.metadata.create_all(bind=self.engine)
    
    # Sign Data Management
    def save_sign_data(self, 
                      sign_name: str,
                      landmarks: List[List[float]],
                      image_data: Optional[bytes] = None,
                      image_path: Optional[str] = None,
                      confidence_score: float = 0.0,
                      language: str = "ASL",
                      is_verified: bool = False) -> int:
        """Save sign data to database"""
        db = self.get_session()
        try:
            # Convert landmarks to JSON string
            landmarks_json = json.dumps(landmarks)
            
            sign_data = SignData(
                sign_name=sign_name,
                language=language,
                confidence_score=confidence_score,
                hand_landmarks=landmarks_json,
                image_path=image_path,
                image_data=image_data,
                is_verified=is_verified,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            db.add(sign_data)
            db.commit()
            db.refresh(sign_data)
            
            return sign_data.id
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    def get_sign_data(self, sign_id: int) -> Optional[SignData]:
        """Get sign data by ID"""
        db = self.get_session()
        try:
            return db.query(SignData).filter(SignData.id == sign_id).first()
        finally:
            db.close()
    
    def get_signs_by_name(self, sign_name: str, language: str = "ASL") -> List[SignData]:
        """Get all sign data for a specific sign name"""
        db = self.get_session()
        try:
            return db.query(SignData).filter(
                SignData.sign_name == sign_name,
                SignData.language == language
            ).all()
        finally:
            db.close()
    
    def get_all_signs(self, language: Optional[str] = None, limit: int = 100) -> List[SignData]:
        """Get all sign data with optional filtering"""
        db = self.get_session()
        try:
            query = db.query(SignData)
            if language:
                query = query.filter(SignData.language == language)
            return query.order_by(SignData.created_at.desc()).limit(limit).all()
        finally:
            db.close()
    
    def update_sign_verification(self, sign_id: int, is_verified: bool, user_feedback: Optional[str] = None):
        """Update sign verification status"""
        db = self.get_session()
        try:
            sign_data = db.query(SignData).filter(SignData.id == sign_id).first()
            if sign_data:
                sign_data.is_verified = is_verified
                if user_feedback:
                    sign_data.user_feedback = user_feedback
                sign_data.updated_at = datetime.utcnow()
                db.commit()
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    def delete_sign_data(self, sign_id: int) -> bool:
        """Delete sign data"""
        db = self.get_session()
        try:
            sign_data = db.query(SignData).filter(SignData.id == sign_id).first()
            if sign_data:
                db.delete(sign_data)
                db.commit()
                return True
            return False
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    def delete_all_signs(self) -> int:
        """Delete all sign data from database"""
        db = self.get_session()
        try:
            count = db.query(SignData).count()
            db.query(SignData).delete()
            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    # Training Data Management
    def get_training_data(self, language: str = "ASL") -> List[tuple]:
        """Get training data for model training"""
        db = self.get_session()
        try:
            signs = db.query(SignData).filter(
                SignData.language == language,
                SignData.is_verified == True
            ).all()
            
            training_data = []
            for sign in signs:
                try:
                    landmarks = json.loads(sign.hand_landmarks)
                    # Flatten landmarks for training
                    features = []
                    for hand in landmarks:
                        for landmark in hand:
                            features.extend(landmark)
                    # Pad to fixed size
                    while len(features) < 126:  # 21 landmarks * 3 coords * 2 hands
                        features.append(0.0)
                    features = features[:126]
                    
                    training_data.append((np.array(features), sign.sign_name))
                except Exception as e:
                    print(f"Error processing sign {sign.id}: {e}")
                    continue
            
            return training_data
        finally:
            db.close()
    
    def get_sign_statistics(self) -> Dict[str, Any]:
        """Get statistics about sign data"""
        db = self.get_session()
        try:
            total_signs = db.query(SignData).count()
            verified_signs = db.query(SignData).filter(SignData.is_verified == True).count()
            asl_signs = db.query(SignData).filter(SignData.language == "ASL").count()
            isl_signs = db.query(SignData).filter(SignData.language == "ISL").count()
            
            # Get unique sign names
            unique_signs = db.query(SignData.sign_name).distinct().count()
            
            return {
                'total_signs': total_signs,
                'verified_signs': verified_signs,
                'asl_signs': asl_signs,
                'isl_signs': isl_signs,
                'unique_signs': unique_signs,
                'verification_rate': verified_signs / total_signs if total_signs > 0 else 0
            }
        finally:
            db.close()
    
    def get_skeleton_reference(self, sign_name: str) -> Optional[Dict[str, Any]]:
        """Get skeleton reference data for a specific sign"""
        db = self.get_session()
        try:
            # Get the best example of this sign (highest confidence)
            sign_data = db.query(SignData).filter(
                SignData.sign_name == sign_name
            ).order_by(SignData.confidence_score.desc()).first()
            
            if sign_data and sign_data.hand_landmarks:
                landmarks = json.loads(sign_data.hand_landmarks)
                return {
                    'sign_name': sign_data.sign_name,
                    'landmarks': landmarks,
                    'confidence': sign_data.confidence_score,
                    'language': sign_data.language,
                    'is_verified': sign_data.is_verified
                }
            return None
        finally:
            db.close()
    
    def get_all_skeleton_references(self) -> Dict[str, Dict[str, Any]]:
        """Get skeleton reference data for all signs"""
        db = self.get_session()
        try:
            references = {}
            signs = db.query(SignData).all()
            
            for sign in signs:
                if sign.hand_landmarks:
                    landmarks = json.loads(sign.hand_landmarks)
                    if sign.sign_name not in references or sign.confidence_score > references[sign.sign_name]['confidence']:
                        references[sign.sign_name] = {
                            'sign_name': sign.sign_name,
                            'landmarks': landmarks,
                            'confidence': sign.confidence_score,
                            'language': sign.language,
                            'is_verified': sign.is_verified
                        }
            
            return references
        finally:
            db.close()
    
    # User Session Management
    def create_user_session(self, session_id: str, language_preference: str = "ASL") -> int:
        """Create a new user session"""
        db = self.get_session()
        try:
            session = UserSession(
                session_id=session_id,
                language_preference=language_preference,
                start_time=datetime.utcnow()
            )
            db.add(session)
            db.commit()
            db.refresh(session)
            return session.id
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    def update_user_session(self, session_id: str, signs_recognized: int, accuracy_score: float):
        """Update user session with recognition results"""
        db = self.get_session()
        try:
            session = db.query(UserSession).filter(UserSession.session_id == session_id).first()
            if session:
                session.total_signs_recognized = signs_recognized
                session.accuracy_score = accuracy_score
                session.end_time = datetime.utcnow()
                db.commit()
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    # Model Performance Management
    def save_model_performance(self, 
                              model_version: str,
                              accuracy: float,
                              precision: Optional[float] = None,
                              recall: Optional[float] = None,
                              f1_score: Optional[float] = None,
                              dataset_size: Optional[int] = None,
                              notes: Optional[str] = None):
        """Save model performance metrics"""
        db = self.get_session()
        try:
            performance = ModelPerformance(
                model_version=model_version,
                accuracy=accuracy,
                precision=precision,
                recall=recall,
                f1_score=f1_score,
                dataset_size=dataset_size,
                notes=notes,
                test_date=datetime.utcnow()
            )
            db.add(performance)
            db.commit()
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    def get_model_performance_history(self) -> List[ModelPerformance]:
        """Get model performance history"""
        db = self.get_session()
        try:
            return db.query(ModelPerformance).order_by(ModelPerformance.test_date.desc()).all()
        finally:
            db.close()
    
    # Image Management
    def save_image_from_array(self, image_array: np.ndarray, sign_name: str) -> str:
        """Save image array to database and return image path"""
        # Convert numpy array to PIL Image
        if len(image_array.shape) == 3:
            image = Image.fromarray(image_array)
        else:
            image = Image.fromarray(image_array.astype('uint8'))
        
        # Convert to bytes
        img_buffer = io.BytesIO()
        image.save(img_buffer, format='PNG')
        img_bytes = img_buffer.getvalue()
        
        # Save to database
        sign_id = self.save_sign_data(
            sign_name=sign_name,
            landmarks=[],  # Will be updated later
            image_data=img_bytes
        )
        
        return f"sign_image_{sign_id}.png"
    
    def get_image_data(self, sign_id: int) -> Optional[bytes]:
        """Get image data for a sign"""
        sign_data = self.get_sign_data(sign_id)
        return sign_data.image_data if sign_data else None
    
    def export_training_dataset(self, language: str = "ASL") -> Dict[str, Any]:
        """Export training dataset for external use"""
        training_data = self.get_training_data(language)
        statistics = self.get_sign_statistics()
        
        return {
            'language': language,
            'training_data': training_data,
            'statistics': statistics,
            'export_date': datetime.utcnow().isoformat()
        }
