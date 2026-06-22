"""
Error handling utilities for SignSpeak++
"""

import traceback
import logging
from typing import Optional, Callable, Any
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/signspeak.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def handle_streamlit_error(func: Callable) -> Callable:
    """Decorator to handle errors in Streamlit functions"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {str(e)}")
            logger.error(traceback.format_exc())
            
            # Try to import streamlit and show error
            try:
                import streamlit as st
                st.error(f"An error occurred: {str(e)}")
                st.error("Check the logs for more details.")
            except ImportError:
                print(f"Error in {func.__name__}: {str(e)}")
            
            return None
    return wrapper

def safe_import(module_name: str, package: Optional[str] = None) -> Any:
    """Safely import a module with error handling"""
    try:
        if package:
            return __import__(module_name, fromlist=[package])
        else:
            return __import__(module_name)
    except ImportError as e:
        logger.warning(f"Failed to import {module_name}: {e}")
        return None

def log_system_info():
    """Log system information for debugging"""
    import platform
    import sys
    
    logger.info(f"Python version: {sys.version}")
    logger.info(f"Platform: {platform.platform()}")
    logger.info(f"Architecture: {platform.architecture()}")
    
    # Log installed packages
    try:
        import pkg_resources
        installed_packages = [d.project_name for d in pkg_resources.working_set]
        logger.info(f"Installed packages: {len(installed_packages)}")
    except ImportError:
        logger.warning("Could not get installed packages list")

def create_directories():
    """Create necessary directories"""
    import os
    from pathlib import Path
    
    directories = ['logs', 'models', 'data', 'temp']
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        logger.info(f"Created directory: {directory}")

def check_camera_availability() -> bool:
    """Check if camera is available"""
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            return ret
        return False
    except Exception as e:
        logger.error(f"Camera check failed: {e}")
        return False

def check_database_connection() -> bool:
    """Check if database connection works"""
    try:
        from services.database_service import DatabaseService
        db = DatabaseService()
        db.create_tables()
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False

def system_health_check() -> dict:
    """Perform a comprehensive system health check"""
    health_status = {
        'camera_available': check_camera_availability(),
        'database_connection': check_database_connection(),
        'python_version': sys.version_info >= (3, 8),
        'required_packages': True  # Will be updated by individual checks
    }
    
    # Check required packages
    required_packages = [
        'streamlit', 'opencv-python', 'mediapipe', 'numpy', 
        'sqlalchemy', 'scikit-learn', 'pillow'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    health_status['required_packages'] = len(missing_packages) == 0
    health_status['missing_packages'] = missing_packages
    
    return health_status


