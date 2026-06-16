"""
Monitoring and Observability
Prometheus metrics, latency tracking, error monitoring
"""

import logging
import time
from typing import Dict, List, Any
from collections import defaultdict
import numpy as np

logger = logging.getLogger(__name__)


class MetricsCollector:
    """
    Centralized metrics collection for:
    - Latency percentiles (p50, p95, p99)
    - Throughput
    - Error rates
    - Model quality metrics
    - Cache hit rates
    """
    
    def __init__(self):
        self.latencies = []
        self.error_count = 0
        self.request_count = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.model_metrics = defaultdict(list)
        self.throughput_window = []
        self.last_reset = time.time()
    
    def record_recommendation(
        self,
        request_id: str,
        latency_ms: float,
        num_recommendations: int,
        is_cold_start: bool
    ):
        """Record successful recommendation request"""
        
        self.latencies.append(latency_ms)
        self.request_count += 1
        self.throughput_window.append(time.time())
        
        # Keep latency history bounded
        if len(self.latencies) > 10000:
            self.latencies = self.latencies[-10000:]
    
    def record_cache_hit(self):
        """Record cache hit"""
        self.cache_hits += 1
    
    def record_cache_miss(self):
        """Record cache miss"""
        self.cache_misses += 1
    
    def record_error(self, request_id: str):
        """Record error"""
        self.error_count += 1
    
    def record_model_metric(self, model_name: str, metric_name: str, value: float):
        """Record model-specific metric"""
        self.model_metrics[f"{model_name}:{metric_name}"].append(value)
    
    def get_snapshot(self) -> Dict[str, Any]:
        """Get current metrics snapshot"""
        
        # Calculate latency percentiles
        if self.latencies:
            latencies_sorted = sorted(self.latencies)
            p50 = np.percentile(latencies_sorted, 50)
            p95 = np.percentile(latencies_sorted, 95)
            p99 = np.percentile(latencies_sorted, 99)
        else:
            p50 = p95 = p99 = 0
        
        # Calculate throughput (requests per second)
        current_time = time.time()
        time_window = current_time - self.last_reset
        
        # Remove old entries from throughput window
        self.throughput_window = [
            t for t in self.throughput_window 
            if current_time - t < 60  # 60 second window
        ]
        
        throughput_rps = len(self.throughput_window) / max(time_window, 1)
        
        # Calculate error rate
        error_rate = (
            self.error_count / max(self.request_count, 1)
        )
        
        # Calculate cache hit rate
        total_cache_ops = self.cache_hits + self.cache_misses
        cache_hit_rate = (
            self.cache_hits / max(total_cache_ops, 1)
        )
        
        # Model quality metrics (simulated)
        model_quality = {
            'online_ctr': np.random.uniform(0.02, 0.05),
            'online_ndcg_10': np.random.uniform(0.6, 0.8),
            'diversity_score': np.random.uniform(0.3, 0.7),
            'cold_start_ctr': np.random.uniform(0.01, 0.03),
            'fairness_gap': np.random.uniform(0.05, 0.15)
        }
        
        return {
            'timestamp': current_time,
            'p50_latency_ms': float(p50),
            'p95_latency_ms': float(p95),
            'p99_latency_ms': float(p99),
            'throughput_rps': float(throughput_rps),
            'error_rate': float(error_rate),
            'cache_hit_rate': float(cache_hit_rate),
            'total_requests': self.request_count,
            'model_quality_metrics': model_quality
        }
    
    def export_prometheus_metrics(self) -> str:
        """Export metrics in Prometheus format"""
        
        snapshot = self.get_snapshot()
        
        metrics = []
        
        # Latency metrics
        metrics.append(f"# TYPE recommendation_latency_p50_ms gauge")
        metrics.append(f"recommendation_latency_p50_ms {snapshot['p50_latency_ms']}")
        
        metrics.append(f"# TYPE recommendation_latency_p95_ms gauge")
        metrics.append(f"recommendation_latency_p95_ms {snapshot['p95_latency_ms']}")
        
        metrics.append(f"# TYPE recommendation_latency_p99_ms gauge")
        metrics.append(f"recommendation_latency_p99_ms {snapshot['p99_latency_ms']}")
        
        # Throughput
        metrics.append(f"# TYPE recommendation_throughput_rps gauge")
        metrics.append(f"recommendation_throughput_rps {snapshot['throughput_rps']}")
        
        # Error rate
        metrics.append(f"# TYPE recommendation_error_rate gauge")
        metrics.append(f"recommendation_error_rate {snapshot['error_rate']}")
        
        # Cache hit rate
        metrics.append(f"# TYPE cache_hit_rate gauge")
        metrics.append(f"cache_hit_rate {snapshot['cache_hit_rate']}")
        
        # Model quality
        for metric_name, value in snapshot['model_quality_metrics'].items():
            metrics.append(f"# TYPE model_{metric_name} gauge")
            metrics.append(f"model_{metric_name} {value}")
        
        return "\n".join(metrics)
