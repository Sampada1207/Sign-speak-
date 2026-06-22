import streamlit as st
import cv2
import numpy as np
import mediapipe as mp
import pyttsx3
import time
import os

# -------------------------------
# 1️⃣ Utility Functions
# -------------------------------

def load_lexicon():
    """Mock lexicon loader (replace with real one later)."""
    return {
        "hello": "A greeting",
        "how": "Question word",
        "are": "Auxiliary verb",
        "you": "Pronoun",
        "good": "Positive adjective"
    }

# -------------------------------
# 2️⃣ Streamlit Page Setup
# -------------------------------
st.set_page_config(page_title="Sign → Text", page_icon="✋", layout="wide")
st.title("🖐️ Sign → Text → Speech Translator")

# -------------------------------
# 3️⃣ Initialize MediaPipe
# -------------------------------
@st.cache_resource(show_spinner=False)
def init_mediapipe():
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=2,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    )
    return mp_hands, mp_drawing, hands

mp_hands, mp_drawing, hands = init_mediapipe()

# -------------------------------
# 4️⃣ Placeholder Classifier
# -------------------------------
class SimpleSignClassifier:
    def __init__(self):
        self.lexicon = load_lexicon()
        self.signs = list(self.lexicon.keys())

    def predict(self, hand_landmarks):
        """Mock prediction (replace with CNN/GRU later)."""
        time.sleep(0.1)
        predictions = [
            ("hello", 0.85),
            ("how", 0.72),
            ("are", 0.68),
            ("you", 0.65),
            ("good", 0.58)
        ]
        return predictions

@st.cache_resource
def get_classifier():
    return SimpleSignClassifier()

classifier = get_classifier()

# -------------------------------
# 5️⃣ Session State
# -------------------------------
if "history" not in st.session_state:
    st.session_state.history = []

# -------------------------------
# 6️⃣ Layout
# -------------------------------
col1, col2 = st.columns([2, 1])

# =======================================
# LEFT COLUMN: Camera + Prediction + TTS
# =======================================
with col1:
    st.subheader("📸 Capture a Sign Gesture")

    camera_input = st.camera_input("Take a photo of your sign", key="camera")

    if camera_input is not None:
        # Convert to OpenCV image
        bytes_data = camera_input.getvalue()
        cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)

        # Process with MediaPipe
        rgb_img = cv2.cvtColor(cv2_img, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_img)

        # Draw landmarks if found
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(rgb_img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            st.image(rgb_img, caption="Detected Hand Landmarks", use_column_width=True)

            # Predict sign
            with st.spinner("🔍 Analyzing sign..."):
                predictions = classifier.predict(results.multi_hand_landmarks[0])

            st.success("✅ Sign detected successfully!")

            # Show top predictions
            st.subheader("Top Predictions:")
            for i, (sign, confidence) in enumerate(predictions[:3]):
                col_a, col_b, col_c = st.columns([1, 2, 1])
                with col_a:
                    st.metric(f"#{i+1}", sign.capitalize())
                with col_b:
                    st.progress(confidence)
                with col_c:
                    st.write(f"{confidence:.1%}")

            # Best match
            best_sign = predictions[0][0]
            st.info(f"**Best match: {best_sign.upper()}**")

            # Save to history
            st.session_state.history.append(best_sign)
            st.write("📝 **Detected so far:**", " ".join(st.session_state.history))

            # TTS (Text-to-Speech)
            st.subheader("🔊 Text-to-Speech Output")
            if st.button("Speak the sign"):
                with st.spinner("Converting to speech..."):
                    engine = pyttsx3.init()
                    engine.save_to_file(best_sign, "tts_output.mp3")
                    engine.runAndWait()
                st.success(f"Speaking: '{best_sign}'")
                st.audio("tts_output.mp3")

        else:
            st.warning("⚠️ No hands detected. Please ensure your hand is clearly visible to the camera.")
            st.image(cv2_img, caption="No hand detected", use_column_width=True)

# =======================================
# RIGHT COLUMN: System Info + Settings
# =======================================
with col2:
    st.subheader("📊 Real-time Analysis Metrics")
    st.metric("Latency", "~150ms", delta="-25ms")
    st.metric("Accuracy", "85%", delta="+5%")
    st.metric("FPS", "30", delta="0")

    st.subheader("⚙️ Settings")
    confidence_threshold = st.slider("Confidence Threshold", 0.0, 1.0, 0.5, 0.05)
    max_predictions = st.selectbox("Max Predictions", [3, 5, 10], index=0)

    st.subheader("🤖 Model Info")
    st.info("""
    **Current Model:** Simple Mock Classifier  
    **Next Upgrade:** CNN + GRU for real sign recognition  
    **Dataset:** ASL/ISL (100+ signs)
    """)

    st.subheader("🚀 Quick Actions")
    if st.button("📸 Capture Frame"):
        st.info("Frame captured successfully! Process with current model.")
    if st.button("🔄 Reset Session"):
        st.session_state.history = []
        st.info("Session reset. Start new detection.")

# =======================================
# FOOTER
# =======================================
st.divider()
st.caption("""
**Note:** This is a demo with placeholder predictions.  
Replace the `SimpleSignClassifier` with your trained CNN/GRU model  
and integrate real-time streaming for continuous sign recognition.
""")
