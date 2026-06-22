#!/usr/bin/env python3
"""
SignSpeak++ Application Startup Script
Advanced Sign Language Recognition Platform
"""

import os
import sys
import subprocess
from pathlib import Path

def check_requirements():
    """Check if all required packages are installed"""
    print("🔍 Checking requirements...")
    
    required_packages = [
        'streamlit', 'opencv-python', 'mediapipe', 'numpy', 
        'sqlalchemy', 'scikit-learn', 'pillow', 'pandas'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package}")
    
    if missing_packages:
        print(f"\n⚠️ Missing packages: {', '.join(missing_packages)}")
        print("Installing missing packages...")
        
        for package in missing_packages:
            try:
                subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
                print(f"✅ Installed {package}")
            except subprocess.CalledProcessError:
                print(f"❌ Failed to install {package}")
                return False
    
    return True

def setup_directories():
    """Create necessary directories"""
    print("📁 Setting up directories...")
    
    directories = [
        'app/models',
        'app/database',
        'app/core',
        'app/services',
        'app/assets/uploads',
        'logs'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✅ Created {directory}")

def initialize_database():
    """Initialize the database"""
    print("🗄️ Initializing database...")
    
    try:
        # Add app directory to path
        app_dir = Path(__file__).parent / "app"
        sys.path.insert(0, str(app_dir))
        
        from services.database_service import DatabaseService
        db_service = DatabaseService()
        db_service.create_tables()
        print("✅ Database initialized successfully")
        return True
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False

def start_application():
    """Start the Streamlit application"""
    print("🚀 Starting SignSpeak++ application...")
    
    try:
        # Use virtual environment if available
        venv_python = './venv/bin/python'
        if os.path.exists(venv_python):
            python_executable = venv_python
        else:
            python_executable = sys.executable
        
        # Change to app directory
        os.chdir('app')
        
        # Start Streamlit
        subprocess.run([
            python_executable, '-m', 'streamlit', 'run', 'streamlit_app.py',
            '--server.port', '8501',
            '--server.address', '0.0.0.0',
            '--browser.gatherUsageStats', 'false'
        ])
    except KeyboardInterrupt:
        print("\n👋 Application stopped by user")
    except Exception as e:
        print(f"❌ Failed to start application: {e}")

def main():
    """Main startup function"""
    print("🌟 SignSpeak++ - Advanced Sign Language Recognition Platform")
    print("=" * 60)
    
    # Check if we're in the right directory
    if not Path('app').exists():
        print("❌ Please run this script from the project root directory")
        sys.exit(1)
    
    # Setup steps
    if not check_requirements():
        print("❌ Requirements check failed")
        sys.exit(1)
    
    setup_directories()
    
    if not initialize_database():
        print("❌ Database initialization failed")
        sys.exit(1)
    
    print("\n✅ Setup completed successfully!")
    print("🌐 The application will be available at: http://localhost:8501")
    print("📱 Press Ctrl+C to stop the application")
    print("=" * 60)
    
    # Start the application
    start_application()

if __name__ == "__main__":
    main()
