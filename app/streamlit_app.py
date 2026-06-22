import streamlit as st
import sys
from pathlib import Path

# Add app directory to path
try:
    app_dir = Path(__file__).parent
except NameError:
    # Handle case when __file__ is not defined (e.g., in testing)
    app_dir = Path.cwd()
sys.path.append(str(app_dir))

from services.database_service import DatabaseService

st.set_page_config(
    page_title="SignSpeak++", 
    page_icon="👐", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Clean, Notion-like CSS (kept for backward compatibility; global.css overrides)
# Clean, Notion-like CSS
st.markdown("""
<style>
    /* Global styles */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    
    /* Header */
    .main-header {
        background: #ffffff;
        padding: 3rem 2rem;
        border-radius: 8px;
        color: #37352f;
        text-align: center;
        margin-bottom: 2rem;
        border: 1px solid #e9e9e7;
    }
    
    .main-header h1 {
        color: #37352f;
        font-size: 2.5rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
    }
    
    .main-header h3 {
        color: #787774;
        font-weight: 400;
        margin-bottom: 1rem;
    }
    
    .main-header p {
        color: #9b9a97;
        font-size: 1.1rem;
    }
    
    /* Feature cards */
    .feature-card {
        background: #ffffff;
        padding: 1.5rem;
        border-radius: 6px;
        border: 1px solid #e9e9e7;
        transition: all 0.2s ease;
        height: 100%;
        color: #37352f;
        margin-bottom: 1rem;
    }
    
    .feature-card:hover {
        border-color: #d9d9d7;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    
    .feature-card h3 {
        color: #37352f;
        margin-bottom: 0.75rem;
        font-size: 1.25rem;
        font-weight: 600;
    }
    
    .feature-card p {
        color: #787774;
        line-height: 1.5;
        margin-bottom: 1rem;
    }
    
    .feature-card ul {
        color: #9b9a97;
        margin: 0;
        padding-left: 1.2rem;
    }
    
    .feature-card li {
        margin-bottom: 0.25rem;
    }
    
    /* Buttons */
    .stButton > button {
        background: #37352f;
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0.75rem 1.5rem;
        font-weight: 500;
        transition: all 0.2s ease;
        font-size: 0.95rem;
    }
    
    .stButton > button:hover {
        background: #2f2e2a;
        box-shadow: 0 2px 8px rgba(55, 53, 47, 0.2);
    }
    
    .stButton > button:focus {
        box-shadow: 0 0 0 2px rgba(55, 53, 47, 0.3);
    }
    
    /* Primary button */
    .stButton > button[kind="primary"] {
        background: #37352f;
    }
    
    .stButton > button[kind="primary"]:hover {
        background: #2f2e2a;
    }
    
    /* Secondary button */
    .stButton > button[kind="secondary"] {
        background: #ffffff;
        color: #37352f;
        border: 1px solid #e9e9e7;
    }
    
    .stButton > button[kind="secondary"]:hover {
        background: #f7f6f3;
        border-color: #d9d9d7;
    }
    
    /* Sidebar */
    .css-1d391kg {
        background: #f7f6f3;
    }
    
    /* Metrics */
    .metric-box {
        background: #ffffff;
        padding: 1.5rem;
        border-radius: 6px;
        text-align: center;
        border: 1px solid #e9e9e7;
        color: #37352f;
    }
    
    .metric-box h2 {
        color: #37352f;
        margin: 0;
        font-size: 2rem;
        font-weight: 600;
    }
    
    .metric-box p {
        color: #9b9a97;
        margin: 0.5rem 0 0 0;
        font-size: 0.9rem;
    }
    
    /* Stats container */
    .stats-container {
        background: #f7f6f3;
        padding: 2rem;
        border-radius: 6px;
        margin: 2rem 0;
        border: 1px solid #e9e9e7;
    }
    
    .stats-container h3 {
        color: #37352f;
        margin-bottom: 1.5rem;
        font-weight: 600;
    }
    
    /* Form elements */
    .stSelectbox > div > div {
        background: white;
        border: 1px solid #e9e9e7;
        border-radius: 6px;
    }
    
    .stTextInput > div > div > input {
        border: 1px solid #e9e9e7;
        border-radius: 6px;
        background: white;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #37352f;
        box-shadow: 0 0 0 2px rgba(55, 53, 47, 0.1);
    }
    
    /* Divider */
    .stDivider {
        border-color: #e9e9e7;
    }
    
    /* Footer */
    .footer {
        text-align: center;
        color: #9b9a97;
        padding: 2rem;
        font-size: 0.9rem;
    }
    
    .footer h4 {
        color: #787774;
        margin-bottom: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

# Initialize database
@st.cache_resource
def init_database():
    db_service = DatabaseService()
    db_service.create_tables()
    return db_service

db_service = init_database()

# Clean, minimal header
st.markdown("""
<div class="main-header">
    <h1>SignSpeak</h1>
    <h3>Sign Language Recognition</h3>
    <p>Learn and practice sign language alphabet with real-time recognition</p>
</div>
""", unsafe_allow_html=True)

# Clean sidebar
with st.sidebar:
    st.markdown("### System Status")
    
    # Database stats
    stats = db_service.get_sign_statistics()
    
    st.metric("Total Signs", stats['total_signs'])
    st.metric("Verified Signs", stats['verified_signs'])
    st.metric("Unique Signs", stats['unique_signs'])
    st.metric("Verification Rate", f"{stats['verification_rate']:.1%}")
    
    st.divider()
    
    st.markdown("### Quick Actions")
    if st.button("Refresh Database"):
        st.rerun()
    
    if st.button("View Analytics"):
        st.info("Analytics dashboard coming soon!")
    
    if st.button("System Settings"):
        st.info("Settings panel coming soon!")

# Main content - Clean and focused
st.markdown("### Core Features")

# Feature cards - Professional and minimal
col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    <div class="feature-card">
        <h3>Real-Time Recognition</h3>
        <p>Advanced sign language alphabet recognition with high accuracy</p>
        <ul>
            <li>Live video processing</li>
            <li>Instant feedback</li>
            <li>Confidence scoring</li>
            <li>Professional grade accuracy</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div class="feature-card">
        <h3>Alphabet Learning</h3>
        <p>Structured learning system focused on sign language alphabet</p>
        <ul>
            <li>A-Z alphabet signs</li>
            <li>Interactive practice</li>
            <li>Progress tracking</li>
            <li>Reliable recognition</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="feature-card">
        <h3>Practice Mode</h3>
        <p>Practice individual letters and improve your signing skills</p>
        <ul>
            <li>Letter-by-letter practice</li>
            <li>Instant corrections</li>
            <li>Performance metrics</li>
            <li>Skill improvement tracking</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div class="feature-card">
        <h3>Professional Tools</h3>
        <p>Advanced features for educators and professionals</p>
        <ul>
            <li>Data management</li>
            <li>Performance analytics</li>
            <li>System monitoring</li>
            <li>Export capabilities</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

# Clean navigation
st.markdown("### Get Started")

# Prominent real-time recognition button
if st.button("✨ Clean Real-time Recognition", type="primary", use_container_width=True):
    st.switch_page("pages/10_clean_realtime.py")

st.markdown("---")

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("📷 Single Sign Recognition", use_container_width=True):
        st.switch_page("pages/01_sign_to_text.py")

with col2:
    if st.button("📚 Learn Alphabet", use_container_width=True):
        st.switch_page("pages/03_learn.py")

with col3:
    if st.button("🎙️ Text to Sign", use_container_width=True):
        st.switch_page("pages/02_speech_to_sign.py")

# Secondary navigation
col4, col5 = st.columns(2)

with col4:
    if st.button("Manage Data", use_container_width=True):
        st.switch_page("pages/05_sign_management.py")

with col5:
    if st.button("Clean Real-time", use_container_width=True):
        st.switch_page("pages/10_clean_realtime.py")

# Statistics dashboard
st.markdown("""
<div class="stats-container">
    <h3>📈 Platform Statistics</h3>
</div>
""", unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("""
    <div class="metric-box">
        <h2>{}</h2>
        <p>Total Signs</p>
    </div>
    """.format(stats['total_signs']), unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="metric-box">
        <h2>{}</h2>
        <p>Verified Signs</p>
    </div>
    """.format(stats['verified_signs']), unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="metric-box">
        <h2>{}</h2>
        <p>ASL Signs</p>
    </div>
    """.format(stats['asl_signs']), unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="metric-box">
        <h2>{}</h2>
        <p>ISL Signs</p>
    </div>
    """.format(stats['isl_signs']), unsafe_allow_html=True)

# Clean footer
st.divider()
st.markdown("""
<div class="footer">
    <h4>SignSpeak</h4>
    <p>Advanced alphabet recognition with real-time processing</p>
</div>
""", unsafe_allow_html=True)