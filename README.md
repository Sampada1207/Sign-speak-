# 🚀 SignSpeak++ - Advanced Sign Language Recognition Platform

A comprehensive, real-time sign language recognition system powered by MediaPipe, machine learning, and modern web technologies. SignSpeak++ provides bidirectional communication between sign language and text/speech with an intuitive, market-ready interface.

## ✨ Features

### 🎥 Real-Time Recognition
- **Advanced MediaPipe Integration**: Multi-hand detection with high accuracy
- **Real-time Video Processing**: 30+ FPS processing with optimized performance
- **Machine Learning Models**: KNN-based classification with confidence scoring
- **Multi-language Support**: ASL, ISL, BSL, and custom sign languages

### 📚 Database Management
- **SQLite Database**: Robust data storage with SQLAlchemy ORM
- **Sign Image Storage**: Binary storage with metadata tracking
- **Verification System**: User feedback and sign verification
- **Training Data Export**: Export datasets for external model training

### 🎓 Learning System
- **Interactive Learning**: Visual sign demonstrations and practice exercises
- **Progress Tracking**: User progress and performance metrics
- **Multi-modal Learning**: Visual, audio, and text-based learning

### 🎙️ Speech Integration
- **Text-to-Speech**: Convert recognized signs to spoken words
- **Speech-to-Text**: Convert speech to sign language demonstrations
- **Voice Chatbot**: Intelligent conversational AI for sign language practice

### 🎨 Modern UI/UX
- **Streamlit Interface**: Beautiful, responsive web interface
- **Real-time Metrics**: Live performance monitoring and statistics
- **Mobile Responsive**: Works on desktop, tablet, and mobile devices
- **Dark/Light Themes**: Customizable interface themes

## 🛠️ Technology Stack

- **Frontend**: Streamlit, HTML/CSS, JavaScript
- **Backend**: Python, FastAPI, SQLAlchemy
- **Computer Vision**: MediaPipe, OpenCV, NumPy
- **Machine Learning**: Scikit-learn, KNN Classification
- **Database**: SQLite with SQLAlchemy ORM
- **Audio**: pyttsx3, gTTS, sounddevice
- **Image Processing**: PIL, OpenCV

## 📦 Installation

### Prerequisites
- Python 3.8 or higher
- Webcam or camera device
- 4GB+ RAM recommended
- Modern web browser

### Quick Start

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd signspeakpp_starter
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python start_app.py
   ```

4. **Access the application**
   Open your browser and navigate to `http://localhost:8501`

### Manual Installation

1. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install packages**
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize database**
   ```bash
   cd app
   python -c "from services.database_service import DatabaseService; DatabaseService().create_tables()"
   ```

4. **Start the application**
   ```bash
   streamlit run streamlit_app.py
   ```

## 🚀 Usage

### Real-Time Recognition
1. Navigate to "Start Recognition" page
2. Click "Start Recognition" to begin camera feed
3. Show signs to the camera for real-time recognition
4. View predictions with confidence scores
5. Save recognized signs to database

### Adding Signs to Database
1. Go to "Manage Signs" page
2. Upload images or take photos of signs
3. Enter sign name and language
4. Process and save to database
5. Verify signs for training data

### Learning Mode
1. Access "Learn Signs" page
2. Browse available signs by category
3. Practice with interactive exercises
4. Track your progress and accuracy

### Voice Chatbot
1. Open "Voice Chatbot" page
2. Start a conversation in sign language
3. Receive text and audio responses
4. Practice conversational sign language

## 📊 Database Schema

### SignData Table
- `id`: Primary key
- `sign_name`: Name of the sign (e.g., "HELLO")
- `language`: Sign language type (ASL, ISL, etc.)
- `confidence_score`: Recognition confidence (0.0-1.0)
- `hand_landmarks`: MediaPipe landmark data (JSON)
- `image_path`: Path to sign image
- `image_data`: Binary image data
- `is_verified`: User verification status
- `created_at`: Timestamp
- `updated_at`: Last modified timestamp

### UserSession Table
- `id`: Primary key
- `session_id`: Unique session identifier
- `start_time`: Session start timestamp
- `end_time`: Session end timestamp
- `total_signs_recognized`: Count of recognized signs
- `accuracy_score`: Session accuracy
- `language_preference`: User's preferred sign language

### ModelPerformance Table
- `id`: Primary key
- `model_version`: Model version identifier
- `accuracy`: Model accuracy score
- `precision`: Model precision score
- `recall`: Model recall score
- `f1_score`: Model F1 score
- `test_date`: Performance test date
- `dataset_size`: Training dataset size
- `notes`: Additional notes

## 🔧 Configuration

### MediaPipe Settings
```python
# In core/sign_recognition.py
self.hands = self.mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5,
    model_complexity=1
)
```

### Database Configuration
```python
# In database/models.py
DATABASE_URL = "sqlite:///./signspeak.db"
```

### Performance Settings
```python
# In core/video_processor.py
target_fps = 30
buffer_size = 5
```

## 📈 Performance Optimization

### Real-Time Processing
- **Multi-threading**: Separate threads for capture and processing
- **Frame buffering**: Optimized queue management
- **GPU acceleration**: MediaPipe GPU support when available
- **Memory management**: Efficient image processing and cleanup

### Database Optimization
- **Indexing**: Optimized database indexes for fast queries
- **Connection pooling**: Efficient database connections
- **Batch operations**: Bulk insert/update operations
- **Data compression**: Compressed image storage

## 🧪 Testing

### Unit Tests
```bash
python -m pytest tests/
```

### Integration Tests
```bash
python -m pytest tests/integration/
```

### Performance Tests
```bash
python tests/performance_test.py
```

## 📱 Mobile Support

The application is fully responsive and works on:
- **Desktop**: Full feature set with optimal performance
- **Tablet**: Touch-optimized interface
- **Mobile**: Simplified interface for smaller screens

## 🔒 Security Features

- **Data Privacy**: Local database storage
- **User Sessions**: Secure session management
- **Input Validation**: Sanitized user inputs
- **Error Handling**: Graceful error recovery

## 🚀 Deployment

### Local Deployment
```bash
python start_app.py
```

### Docker Deployment
```bash
docker build -t signspeakpp .
docker run -p 8501:8501 signspeakpp
```

### Cloud Deployment
- **Heroku**: Ready for Heroku deployment
- **AWS**: Compatible with AWS services
- **Google Cloud**: Works with Google Cloud Platform

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new features
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **MediaPipe**: Google's framework for building perception pipelines
- **Streamlit**: For the amazing web framework
- **OpenCV**: Computer vision library
- **SQLAlchemy**: Python SQL toolkit and ORM

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Check the documentation
- Join our community discussions

## 🔮 Roadmap

### Version 2.0
- [ ] Advanced neural network models
- [ ] Multi-person sign recognition
- [ ] Cloud-based model training
- [ ] Mobile app development
- [ ] API for third-party integration

### Version 3.0
- [ ] Real-time translation between sign languages
- [ ] Augmented reality integration
- [ ] Advanced analytics dashboard
- [ ] Multi-language support expansion

---

**SignSpeak++** - Bridging communication gaps through technology 🌟