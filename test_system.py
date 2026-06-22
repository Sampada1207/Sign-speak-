#!/usr/bin/env python3
"""
SignSpeak++ System Test Script
Tests all major components of the system
"""

import sys
import os
from pathlib import Path

# Add app directory to path
app_dir = Path(__file__).parent / "app"
sys.path.append(str(app_dir))

def test_imports():
    """Test if all required modules can be imported"""
    print("🔍 Testing imports...")
    
    try:
        import streamlit as st
        print("✅ Streamlit")
    except ImportError as e:
        print(f"❌ Streamlit: {e}")
        return False
    
    try:
        import cv2
        print("✅ OpenCV")
    except ImportError as e:
        print(f"❌ OpenCV: {e}")
        return False
    
    try:
        import mediapipe as mp
        print("✅ MediaPipe")
    except ImportError as e:
        print(f"❌ MediaPipe: {e}")
        return False
    
    try:
        import numpy as np
        print("✅ NumPy")
    except ImportError as e:
        print(f"❌ NumPy: {e}")
        return False
    
    try:
        from sqlalchemy import create_engine
        print("✅ SQLAlchemy")
    except ImportError as e:
        print(f"❌ SQLAlchemy: {e}")
        return False
    
    return True

def test_database():
    """Test database functionality"""
    print("\n🗄️ Testing database...")
    
    try:
        from services.database_service import DatabaseService
        db_service = DatabaseService()
        db_service.create_tables()
        print("✅ Database service initialized")
        
        # Test basic operations
        stats = db_service.get_sign_statistics()
        print(f"✅ Database stats: {stats}")
        
        return True
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_mediapipe():
    """Test MediaPipe functionality"""
    print("\n🎥 Testing MediaPipe...")
    
    try:
        from core.sign_recognition import MediaPipeSignRecognizer
        recognizer = MediaPipeSignRecognizer()
        print("✅ MediaPipe recognizer initialized")
        
        # Test performance stats
        stats = recognizer.get_performance_stats()
        print(f"✅ Performance stats: {stats}")
        
        return True
    except Exception as e:
        print(f"❌ MediaPipe test failed: {e}")
        return False

def test_video_processor():
    """Test video processing functionality"""
    print("\n📹 Testing video processor...")
    
    try:
        from core.video_processor import RealTimeVideoProcessor
        processor = RealTimeVideoProcessor()
        print("✅ Video processor initialized")
        
        # Test performance stats
        stats = processor.get_performance_stats()
        print(f"✅ Performance stats: {stats}")
        
        return True
    except Exception as e:
        print(f"❌ Video processor test failed: {e}")
        return False

def test_streamlit_pages():
    """Test if Streamlit pages can be loaded"""
    print("\n📄 Testing Streamlit pages...")
    
    pages = [
        "streamlit_app.py",
        "pages/01_sign_to_text.py",
        "pages/02_speech_to_sign.py",
        "pages/03_learn.py",
        "pages/04_chatbot.py",
        "pages/05_sign_management.py"
    ]
    
    for page in pages:
        page_path = app_dir / page
        if page_path.exists():
            print(f"✅ {page}")
        else:
            print(f"❌ {page} - File not found")
            return False
    
    return True

def main():
    """Run all tests"""
    print("🚀 SignSpeak++ System Test")
    print("=" * 40)
    
    tests = [
        ("Imports", test_imports),
        ("Database", test_database),
        ("MediaPipe", test_mediapipe),
        ("Video Processor", test_video_processor),
        ("Streamlit Pages", test_streamlit_pages)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                print(f"❌ {test_name} test failed")
        except Exception as e:
            print(f"❌ {test_name} test error: {e}")
    
    print("\n" + "=" * 40)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! System is ready to run.")
        print("🚀 Run 'python start_app.py' to start the application.")
    else:
        print("⚠️ Some tests failed. Please check the errors above.")
        print("💡 Try running 'pip install -r requirements.txt' to install missing packages.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)


