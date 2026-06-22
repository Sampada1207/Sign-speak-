#!/usr/bin/env python3
"""
Test sign detection functionality
"""

import sys
import os
from pathlib import Path

# Add app directory to path
app_dir = Path(__file__).parent / "app"
sys.path.append(str(app_dir))

from core.sign_recognition import MediaPipeSignRecognizer
from services.database_service import DatabaseService
import cv2
import numpy as np

def test_sign_detection():
    print("🔍 Testing Sign Detection System")
    print("=" * 50)
    
    # Initialize components
    recognizer = MediaPipeSignRecognizer()
    db_service = DatabaseService()
    db_service.create_tables()
    
    # Create a test image (dummy image)
    test_image = np.zeros((480, 640, 3), dtype=np.uint8)
    test_image[:] = (100, 100, 100)  # Gray background
    
    print("📷 Testing with dummy image...")
    predictions = recognizer.predict(test_image)
    
    print(f"✅ Predictions returned: {len(predictions)}")
    for i, pred in enumerate(predictions):
        print(f"  {i+1}. {pred.sign_name} (confidence: {pred.confidence:.2%})")
    
    # Test database save
    print("\n💾 Testing database save...")
    if predictions:
        best_pred = predictions[0]
        sign_id = db_service.save_sign_data(
            sign_name=best_pred.sign_name,
            landmarks=best_pred.landmarks,
            confidence_score=best_pred.confidence,
            language="ASL"
        )
        print(f"✅ Saved sign with ID: {sign_id}")
    
    # Check database
    print("\n📊 Checking database...")
    signs = db_service.get_all_signs(limit=10)
    print(f"Total signs in database: {len(signs)}")
    for sign in signs:
        print(f"  - {sign.sign_name} (confidence: {sign.confidence_score:.2%})")
    
    print("\n🎉 Test completed!")

if __name__ == "__main__":
    test_sign_detection()


