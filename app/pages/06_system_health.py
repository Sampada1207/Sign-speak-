import streamlit as st
import sys
import time
import psutil
from pathlib import Path
import json
import threading
import queue

# Add app directory to path
try:
    app_dir = Path(__file__).parent.parent
except NameError:
    app_dir = Path.cwd()
sys.path.append(str(app_dir))

from utils.performance import resource_manager, PerformanceMonitor
from services.database_service import DatabaseService

st.set_page_config(page_title="System Health", page_icon="🔧", layout="wide")

# Custom CSS
st.markdown("""
<style>
    .health-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 3px 10px rgba(0,0,0,0.1);
        border-left: 4px solid #667eea;
        margin: 1rem 0;
    }
    .status-good { border-left-color: #4CAF50; }
    .status-warning { border-left-color: #FF9800; }
    .status-error { border-left-color: #f44336; }
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #667eea;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 2rem; border-radius: 15px; color: white; text-align: center; margin-bottom: 2rem;">
    <h1>🔧 System Health Dashboard</h1>
    <p>Real-time monitoring of SignSpeak++ system performance</p>
</div>
""", unsafe_allow_html=True)

# Initialize components
@st.cache_resource
def init_components():
    monitor = PerformanceMonitor()
    db_service = DatabaseService()
    return monitor, db_service

monitor, db_service = init_components()

# Auto-refresh toggle
col1, col2, col3 = st.columns([1, 1, 1])
with col1:
    auto_refresh = st.checkbox("🔄 Auto-refresh", value=True)
with col2:
    refresh_interval = st.selectbox("Refresh Interval", [1, 5, 10, 30], index=1)
with col3:
    if st.button("🔄 Manual Refresh"):
        st.rerun()

# Main dashboard
if auto_refresh:
    time.sleep(refresh_interval)
    st.rerun()

# System Metrics
st.subheader("📊 System Performance")

col1, col2, col3, col4 = st.columns(4)

# Get system metrics
metrics = monitor.get_system_metrics()

with col1:
    cpu_percent = metrics.get('cpu_percent', 0)
    status_class = "status-good" if cpu_percent < 70 else "status-warning" if cpu_percent < 90 else "status-error"
    st.markdown(f"""
    <div class="health-card {status_class}">
        <h4>🖥️ CPU Usage</h4>
        <div class="metric-value">{cpu_percent:.1f}%</div>
        <div>Process: {psutil.Process().cpu_percent():.1f}%</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    memory_percent = metrics.get('memory_percent', 0)
    status_class = "status-good" if memory_percent < 70 else "status-warning" if memory_percent < 90 else "status-error"
    st.markdown(f"""
    <div class="health-card {status_class}">
        <h4>💾 Memory Usage</h4>
        <div class="metric-value">{memory_percent:.1f}%</div>
        <div>Available: {metrics.get('memory_available', 0) // (1024**3):.1f} GB</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    disk_percent = metrics.get('disk_percent', 0)
    status_class = "status-good" if disk_percent < 80 else "status-warning" if disk_percent < 95 else "status-error"
    st.markdown(f"""
    <div class="health-card {status_class}">
        <h4>💿 Disk Usage</h4>
        <div class="metric-value">{disk_percent:.1f}%</div>
        <div>Free: {metrics.get('disk_free', 0) // (1024**3):.1f} GB</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    uptime = metrics.get('uptime', 0)
    st.markdown(f"""
    <div class="health-card status-good">
        <h4>⏱️ Uptime</h4>
        <div class="metric-value">{uptime:.0f}s</div>
        <div>{uptime//3600:.0f}h {(uptime%3600)//60:.0f}m</div>
    </div>
    """, unsafe_allow_html=True)

# Application Metrics
st.subheader("🎯 Application Metrics")

col1, col2 = st.columns(2)

with col1:
    # Database metrics
    db_stats = db_service.get_sign_statistics()
    st.markdown(f"""
    <div class="health-card status-good">
        <h4>🗄️ Database</h4>
        <p><strong>Total Signs:</strong> {db_stats['total_signs']}</p>
        <p><strong>Verified Signs:</strong> {db_stats['verified_signs']}</p>
        <p><strong>Verification Rate:</strong> {db_stats['verification_rate']:.1%}</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    # Performance summary
    perf_summary = resource_manager.get_performance_summary()
    st.markdown(f"""
    <div class="health-card status-good">
        <h4>🚀 Performance</h4>
        <p><strong>Cache Size:</strong> {perf_summary['cache_size']}</p>
        <p><strong>Active Threads:</strong> {perf_summary['active_threads']}</p>
        <p><strong>Status:</strong> Optimal</p>
    </div>
    """, unsafe_allow_html=True)

# Recommendations
st.subheader("💡 Recommendations")

recommendations = perf_summary.get('recommendations', [])
if recommendations:
    for rec in recommendations:
        if "optimal" in rec.lower():
            st.success(f"✅ {rec}")
        elif "warning" in rec.lower() or "high" in rec.lower():
            st.warning(f"⚠️ {rec}")
        else:
            st.error(f"❌ {rec}")
else:
    st.info("No specific recommendations at this time.")

# System Information
st.subheader("ℹ️ System Information")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    <div class="health-card">
        <h4>🖥️ Hardware</h4>
        <p><strong>CPU Cores:</strong> {}</p>
        <p><strong>Total Memory:</strong> {:.1f} GB</p>
        <p><strong>Total Disk:</strong> {:.1f} GB</p>
    </div>
    """.format(
        psutil.cpu_count(),
        metrics.get('memory_total', 0) / (1024**3),
        metrics.get('disk_total', 0) / (1024**3)
    ), unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="health-card">
        <h4>🐍 Python Environment</h4>
        <p><strong>Python Version:</strong> {}</p>
        <p><strong>Platform:</strong> {}</p>
        <p><strong>Architecture:</strong> {}</p>
    </div>
    """.format(
        sys.version.split()[0],
        sys.platform,
        sys.maxsize > 2**32 and "64-bit" or "32-bit"
    ), unsafe_allow_html=True)

# Logs
st.subheader("📝 Recent Logs")

# Create logs directory if it doesn't exist
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)

log_file = logs_dir / "signspeak.log"
if log_file.exists():
    # Read last 20 lines of log file
    with open(log_file, 'r') as f:
        lines = f.readlines()
        recent_lines = lines[-20:] if len(lines) > 20 else lines
    
    if recent_lines:
        st.code('\n'.join(recent_lines), language='text')
    else:
        st.info("No logs available yet.")
else:
    st.info("Log file not found. Logs will appear here once the system starts generating them.")

# System Actions
st.subheader("🔧 System Actions")

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("🧹 Clear Cache"):
        resource_manager.cache.clear()
        st.success("Cache cleared!")

with col2:
    if st.button("🔄 Restart System"):
        st.warning("System restart functionality would be implemented here.")

with col3:
    if st.button("📊 Export Metrics"):
        metrics_data = {
            'timestamp': time.time(),
            'system_metrics': metrics,
            'database_stats': db_stats,
            'performance_summary': perf_summary
        }
        st.download_button(
            label="💾 Download Metrics",
            data=json.dumps(metrics_data, indent=2),
            file_name=f"system_metrics_{int(time.time())}.json",
            mime="application/json"
        )

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #666; padding: 2rem;">
    <h4>🔧 System Health Dashboard</h4>
    <p>Monitor and optimize your SignSpeak++ system performance</p>
</div>
""", unsafe_allow_html=True)


