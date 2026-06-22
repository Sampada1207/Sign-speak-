#!/usr/bin/env python3
"""
Comprehensive System Validation for SignSpeak++
"""

import sys
import os
import traceback
from pathlib import Path

# Add app directory to path
app_dir = Path(__file__).parent / "app"
sys.path.append(str(app_dir))

def test_imports():
    """Test all critical imports"""
    print("🔍 Testing critical imports...")
    
    imports_to_test = [
        ('streamlit', 'st'),
        ('cv2', 'cv2'),
        ('mediapipe', 'mp'),
        ('numpy', 'np'),
        ('sqlalchemy', 'sa'),
        ('sklearn', 'sklearn'),
        ('PIL', 'PIL'),
        ('pandas', 'pd'),
        ('matplotlib', 'plt'),
        ('seaborn', 'sns'),
        ('plotly', 'plotly'),
        ('joblib', 'joblib')
    ]
    
    failed_imports = []
    
    for module_name, alias in imports_to_test:
        try:
            if alias:
                exec(f"import {module_name} as {alias}")
            else:
                exec(f"import {module_name}")
            print(f"✅ {module_name}")
        except ImportError as e:
            print(f"❌ {module_name}: {e}")
            failed_imports.append(module_name)
    
    return len(failed_imports) == 0, failed_imports

def test_database():
    """Test database functionality"""
    print("\n🗄️ Testing database...")
    
    try:
        from services.database_service import DatabaseService
        db = DatabaseService()
        db.create_tables()
        
        # Test basic operations
        stats = db.get_sign_statistics()
        print(f"✅ Database service: {stats}")
        
        # Test sign data operations
        test_sign_id = db.save_sign_data(
            sign_name="TEST_SIGN",
            landmarks=[[[0.1, 0.2, 0.3]]],
            confidence_score=0.95,
            language="ASL"
        )
        print(f"✅ Sign data save: ID {test_sign_id}")
        
        # Test retrieval
        sign_data = db.get_sign_data(test_sign_id)
        if sign_data:
            print(f"✅ Sign data retrieval: {sign_data.sign_name}")
        
        # Clean up test data
        db.delete_sign_data(test_sign_id)
        print("✅ Test data cleaned up")
        
        return True
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        traceback.print_exc()
        return False

def test_mediapipe():
    """Test MediaPipe functionality"""
    print("\n🎥 Testing MediaPipe...")
    
    try:
        from core.sign_recognition import MediaPipeSignRecognizer
        recognizer = MediaPipeSignRecognizer()
        
        # Test performance stats
        stats = recognizer.get_performance_stats()
        print(f"✅ MediaPipe recognizer: {stats}")
        
        # Test with dummy frame
        import numpy as np
        dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        predictions = recognizer.predict(dummy_frame)
        print(f"✅ MediaPipe prediction: {len(predictions)} predictions")
        
        return True
    except Exception as e:
        print(f"❌ MediaPipe test failed: {e}")
        traceback.print_exc()
        return False

def test_video_processor():
    """Test video processing functionality"""
    print("\n📹 Testing video processor...")
    
    try:
        from core.video_processor import RealTimeVideoProcessor
        processor = RealTimeVideoProcessor()
        
        # Test performance stats
        stats = processor.get_performance_stats()
        print(f"✅ Video processor: {stats}")
        
        # Test camera availability
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            print("✅ Camera available")
            cap.release()
        else:
            print("⚠️ Camera not available (this is OK for testing)")
        
        return True
    except Exception as e:
        print(f"❌ Video processor test failed: {e}")
        traceback.print_exc()
        return False

def test_streamlit_pages():
    """Test Streamlit pages"""
    print("\n📄 Testing Streamlit pages...")
    
    pages = [
        "streamlit_app.py",
        "pages/01_sign_to_text.py",
        "pages/02_speech_to_sign.py",
        "pages/03_learn.py",
        "pages/04_chatbot.py",
        "pages/05_sign_management.py"
    ]
    
    failed_pages = []
    
    for page in pages:
        page_path = app_dir / page
        if page_path.exists():
            try:
                # Try to compile the page
                with open(page_path, 'r') as f:
                    code = f.read()
                compile(code, str(page_path), 'exec')
                print(f"✅ {page}")
            except Exception as e:
                print(f"❌ {page}: {e}")
                failed_pages.append(page)
        else:
            print(f"❌ {page}: File not found")
            failed_pages.append(page)
    
    return len(failed_pages) == 0, failed_pages

def test_file_structure():
    """Test file structure and permissions"""
    print("\n📁 Testing file structure...")
    
    required_files = [
        "app/streamlit_app.py",
        "app/pages/01_sign_to_text.py",
        "app/pages/02_speech_to_sign.py",
        "app/pages/03_learn.py",
        "app/pages/04_chatbot.py",
        "app/pages/05_sign_management.py",
        "app/core/sign_recognition.py",
        "app/core/video_processor.py",
        "app/services/database_service.py",
        "app/database/models.py",
        "app/utils/common.py",
        "requirements.txt",
        "start_app.py",
        "test_system.py"
    ]
    
    missing_files = []
    
    for file_path in required_files:
        full_path = Path(__file__).parent / file_path
        if full_path.exists():
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path}: Missing")
            missing_files.append(file_path)
    
    return len(missing_files) == 0, missing_files

def test_permissions():
    """Test file permissions and directory access"""
    print("\n🔐 Testing permissions...")
    
    try:
        # Test write permissions
        test_file = Path(__file__).parent / "test_write.tmp"
        test_file.write_text("test")
        test_file.unlink()
        print("✅ Write permissions")
        
        # Test directory creation
        test_dir = Path(__file__).parent / "test_dir"
        test_dir.mkdir(exist_ok=True)
        test_dir.rmdir()
        print("✅ Directory creation")
        
        return True
    except Exception as e:
        print(f"❌ Permission test failed: {e}")
        return False

def main():
    """Run comprehensive system validation"""
    print("🚀 SignSpeak++ System Validation")
    print("=" * 50)
    
    # Create logs directory
    logs_dir = Path(__file__).parent / "logs"
    logs_dir.mkdir(exist_ok=True)
    
    tests = [
        ("File Structure", test_file_structure),
        ("Imports", test_imports),
        ("Permissions", test_permissions),
        ("Database", test_database),
        ("MediaPipe", test_mediapipe),
        ("Video Processor", test_video_processor),
        ("Streamlit Pages", test_streamlit_pages)
    ]
    
    passed = 0
    total = len(tests)
    failed_tests = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            if isinstance(result, tuple):
                success, details = result
                if not success:
                    failed_tests.append((test_name, details))
            else:
                success = result
            
            if success:
                passed += 1
            else:
                failed_tests.append((test_name, "Test failed"))
                
        except Exception as e:
            print(f"❌ {test_name} test error: {e}")
            failed_tests.append((test_name, str(e)))
    
    print("\n" + "=" * 50)
    print(f"📊 Validation Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! System is ready for production.")
        print("🚀 Run 'python start_app.py' to start the application.")
    else:
        print("⚠️ Some tests failed. Issues to fix:")
        for test_name, details in failed_tests:
            print(f"  - {test_name}: {details}")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)


