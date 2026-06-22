"""
Performance optimization utilities for SignSpeak++
"""

import time
import psutil
import threading
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class PerformanceMonitor:
    """Monitor system performance metrics"""
    
    def __init__(self):
        self.start_time = time.time()
        self.metrics = {}
        self.lock = threading.Lock()
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get current system performance metrics"""
        with self.lock:
            try:
                # CPU usage
                cpu_percent = psutil.cpu_percent(interval=1)
                
                # Memory usage
                memory = psutil.virtual_memory()
                
                # Disk usage
                disk = psutil.disk_usage('/')
                
                # Process info
                process = psutil.Process()
                process_memory = process.memory_info()
                
                metrics = {
                    'cpu_percent': cpu_percent,
                    'memory_total': memory.total,
                    'memory_available': memory.available,
                    'memory_percent': memory.percent,
                    'disk_total': disk.total,
                    'disk_free': disk.free,
                    'disk_percent': (disk.used / disk.total) * 100,
                    'process_memory_rss': process_memory.rss,
                    'process_memory_vms': process_memory.vms,
                    'uptime': time.time() - self.start_time
                }
                
                self.metrics = metrics
                return metrics
                
            except Exception as e:
                logger.error(f"Error getting system metrics: {e}")
                return {}
    
    def log_performance(self):
        """Log current performance metrics"""
        metrics = self.get_system_metrics()
        if metrics:
            logger.info(f"Performance: CPU {metrics['cpu_percent']:.1f}%, "
                       f"Memory {metrics['memory_percent']:.1f}%, "
                       f"Disk {metrics['disk_percent']:.1f}%")

class CacheManager:
    """Simple cache manager for performance optimization"""
    
    def __init__(self, max_size: int = 100):
        self.cache = {}
        self.max_size = max_size
        self.access_times = {}
        self.lock = threading.Lock()
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        with self.lock:
            if key in self.cache:
                self.access_times[key] = time.time()
                return self.cache[key]
            return None
    
    def set(self, key: str, value: Any) -> None:
        """Set value in cache"""
        with self.lock:
            # Remove oldest entries if cache is full
            if len(self.cache) >= self.max_size:
                oldest_key = min(self.access_times.keys(), 
                               key=lambda k: self.access_times[k])
                del self.cache[oldest_key]
                del self.access_times[oldest_key]
            
            self.cache[key] = value
            self.access_times[key] = time.time()
    
    def clear(self) -> None:
        """Clear cache"""
        with self.lock:
            self.cache.clear()
            self.access_times.clear()

class ResourceManager:
    """Manage system resources efficiently"""
    
    def __init__(self):
        self.monitor = PerformanceMonitor()
        self.cache = CacheManager()
        self.thread_pool = []
        self.max_threads = 4
    
    def cleanup_resources(self):
        """Clean up system resources"""
        try:
            # Clear cache
            self.cache.clear()
            
            # Join any remaining threads
            for thread in self.thread_pool:
                if thread.is_alive():
                    thread.join(timeout=1.0)
            
            # Clear thread pool
            self.thread_pool.clear()
            
            logger.info("Resources cleaned up successfully")
            
        except Exception as e:
            logger.error(f"Error cleaning up resources: {e}")
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary"""
        metrics = self.monitor.get_system_metrics()
        
        summary = {
            'system_metrics': metrics,
            'cache_size': len(self.cache.cache),
            'active_threads': len([t for t in self.thread_pool if t.is_alive()]),
            'recommendations': self._get_recommendations(metrics)
        }
        
        return summary
    
    def _get_recommendations(self, metrics: Dict[str, Any]) -> list:
        """Get performance recommendations"""
        recommendations = []
        
        if metrics.get('cpu_percent', 0) > 80:
            recommendations.append("High CPU usage detected. Consider reducing video resolution or frame rate.")
        
        if metrics.get('memory_percent', 0) > 85:
            recommendations.append("High memory usage detected. Consider clearing cache or reducing buffer sizes.")
        
        if metrics.get('disk_percent', 0) > 90:
            recommendations.append("Low disk space. Consider cleaning up temporary files.")
        
        if not recommendations:
            recommendations.append("System performance is optimal.")
        
        return recommendations

# Global resource manager instance
resource_manager = ResourceManager()

def optimize_mediapipe_settings() -> Dict[str, Any]:
    """Get optimized MediaPipe settings based on system performance"""
    metrics = resource_manager.monitor.get_system_metrics()
    
    # Adjust settings based on system performance
    if metrics.get('cpu_percent', 0) > 70:
        # High CPU usage - reduce complexity
        return {
            'model_complexity': 0,
            'min_detection_confidence': 0.7,
            'min_tracking_confidence': 0.5,
            'max_num_hands': 1
        }
    elif metrics.get('memory_percent', 0) > 70:
        # High memory usage - moderate settings
        return {
            'model_complexity': 1,
            'min_detection_confidence': 0.6,
            'min_tracking_confidence': 0.5,
            'max_num_hands': 2
        }
    else:
        # Good performance - use full settings
        return {
            'model_complexity': 2,
            'min_detection_confidence': 0.5,
            'min_tracking_confidence': 0.5,
            'max_num_hands': 2
        }

def optimize_video_settings() -> Dict[str, Any]:
    """Get optimized video settings based on system performance"""
    metrics = resource_manager.monitor.get_system_metrics()
    
    if metrics.get('cpu_percent', 0) > 70:
        return {
            'target_fps': 15,
            'buffer_size': 3,
            'resolution': (320, 240)
        }
    elif metrics.get('memory_percent', 0) > 70:
        return {
            'target_fps': 20,
            'buffer_size': 4,
            'resolution': (480, 360)
        }
    else:
        return {
            'target_fps': 30,
            'buffer_size': 5,
            'resolution': (640, 480)
        }


