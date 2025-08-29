"""
Metrics collection and analysis for customer support agent
"""

import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel


class MetricType(str, Enum):
    """Types of metrics"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMING = "timing"


@dataclass
class MetricData:
    """Individual metric data point"""
    name: str
    value: float
    timestamp: datetime
    tags: Dict[str, str] = field(default_factory=dict)
    metric_type: MetricType = MetricType.GAUGE


class AgentMetrics(BaseModel):
    """Customer support agent performance metrics"""
    
    # Workflow metrics
    total_sessions: int = 0
    successful_sessions: int = 0
    failed_sessions: int = 0
    average_session_duration_ms: float = 0.0
    
    # Stage-specific metrics
    stage_success_rates: Dict[str, float] = {}
    stage_average_durations: Dict[str, float] = {}
    stage_error_counts: Dict[str, int] = {}
    
    # LLM metrics
    total_llm_calls: int = 0
    successful_llm_calls: int = 0
    total_tokens_used: int = 0
    average_llm_response_time_ms: float = 0.0
    llm_cost_estimate_usd: float = 0.0
    
    # Customer metrics
    customer_satisfaction_scores: List[float] = []
    resolution_rates: Dict[str, float] = {}  # by issue type
    escalation_rate: float = 0.0
    
    # System metrics
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0
    active_sessions: int = 0
    
    # Error metrics
    error_rate: float = 0.0
    critical_errors: int = 0
    
    @property
    def success_rate(self) -> float:
        """Overall session success rate"""
        if self.total_sessions == 0:
            return 0.0
        return self.successful_sessions / self.total_sessions
    
    @property
    def llm_success_rate(self) -> float:
        """LLM call success rate"""
        if self.total_llm_calls == 0:
            return 0.0
        return self.successful_llm_calls / self.total_llm_calls
    
    @property
    def average_customer_satisfaction(self) -> float:
        """Average customer satisfaction score"""
        if not self.customer_satisfaction_scores:
            return 0.0
        return sum(self.customer_satisfaction_scores) / len(self.customer_satisfaction_scores)


class MetricsCollector:
    """Collects and aggregates metrics for the customer support agent"""
    
    def __init__(self, retention_hours: int = 24):
        self.retention_hours = retention_hours
        self.metrics_data: Dict[str, deque] = defaultdict(lambda: deque())
        self.counters: Dict[str, float] = defaultdict(float)
        self.gauges: Dict[str, float] = defaultdict(float)
        self.timings: Dict[str, List[float]] = defaultdict(list)
        
        # Session tracking
        self.active_sessions: Dict[str, datetime] = {}
        self.session_metrics: Dict[str, Dict[str, Any]] = {}
        
        # LLM tracking
        self.llm_call_history: List[Dict[str, Any]] = []
        
        # Stage tracking
        self.stage_metrics: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
    
    def _cleanup_old_metrics(self):
        """Remove metrics older than retention period"""
        cutoff_time = datetime.utcnow() - timedelta(hours=self.retention_hours)
        
        for metric_name, data_points in self.metrics_data.items():
            while data_points and data_points[0].timestamp < cutoff_time:
                data_points.popleft()
    
    def record_metric(
        self,
        name: str,
        value: float,
        metric_type: MetricType = MetricType.GAUGE,
        tags: Optional[Dict[str, str]] = None
    ):
        """Record a metric value"""
        tags = tags or {}
        
        metric = MetricData(
            name=name,
            value=value,
            timestamp=datetime.utcnow(),
            tags=tags,
            metric_type=metric_type
        )
        
        self.metrics_data[name].append(metric)
        
        # Update aggregated values
        if metric_type == MetricType.COUNTER:
            self.counters[name] += value
        elif metric_type == MetricType.GAUGE:
            self.gauges[name] = value
        elif metric_type == MetricType.TIMING:
            self.timings[name].append(value)
        
        self._cleanup_old_metrics()
    
    def increment_counter(self, name: str, value: float = 1.0, tags: Optional[Dict[str, str]] = None):
        """Increment a counter metric"""
        self.record_metric(name, value, MetricType.COUNTER, tags)
    
    def set_gauge(self, name: str, value: float, tags: Optional[Dict[str, str]] = None):
        """Set a gauge metric"""
        self.record_metric(name, value, MetricType.GAUGE, tags)
    
    def record_timing(self, name: str, duration_ms: float, tags: Optional[Dict[str, str]] = None):
        """Record a timing metric"""
        self.record_metric(name, duration_ms, MetricType.TIMING, tags)
    
    def start_session(self, session_id: str, customer_id: str):
        """Start tracking a customer session"""
        self.active_sessions[session_id] = datetime.utcnow()
        self.session_metrics[session_id] = {
            "customer_id": customer_id,
            "start_time": datetime.utcnow(),
            "stages_completed": [],
            "errors": [],
            "llm_calls": 0
        }
        
        self.set_gauge("active_sessions", len(self.active_sessions))
    
    def end_session(self, session_id: str, success: bool):
        """End tracking a customer session"""
        if session_id not in self.active_sessions:
            return
        
        start_time = self.active_sessions.pop(session_id)
        duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        # Record session metrics
        self.increment_counter("total_sessions")
        if success:
            self.increment_counter("successful_sessions")
        else:
            self.increment_counter("failed_sessions")
        
        self.record_timing("session_duration", duration_ms)
        self.set_gauge("active_sessions", len(self.active_sessions))
        
        # Clean up session tracking
        if session_id in self.session_metrics:
            del self.session_metrics[session_id]
    
    def record_stage_execution(
        self, 
        stage_name: str, 
        duration_ms: float, 
        success: bool,
        session_id: Optional[str] = None
    ):
        """Record stage execution metrics"""
        tags = {"stage": stage_name, "success": str(success)}
        
        self.record_timing(f"stage.{stage_name}.duration", duration_ms, tags)
        self.increment_counter(f"stage.{stage_name}.executions", tags=tags)
        
        if success:
            self.increment_counter(f"stage.{stage_name}.success", tags=tags)
        else:
            self.increment_counter(f"stage.{stage_name}.errors", tags=tags)
        
        # Update session tracking
        if session_id and session_id in self.session_metrics:
            self.session_metrics[session_id]["stages_completed"].append({
                "stage": stage_name,
                "duration_ms": duration_ms,
                "success": success,
                "timestamp": datetime.utcnow()
            })
        
        # Track stage-specific metrics
        self.stage_metrics[stage_name]["durations"].append(duration_ms)
        if not success:
            self.stage_metrics[stage_name]["errors"].append(datetime.utcnow())
    
    def record_llm_call(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        duration_ms: float,
        success: bool,
        cost_usd: float = 0.0,
        session_id: Optional[str] = None
    ):
        """Record LLM API call metrics"""
        tags = {"model": model, "success": str(success)}
        
        self.increment_counter("llm.calls.total", tags=tags)
        self.increment_counter("llm.tokens.prompt", prompt_tokens, tags=tags)
        self.increment_counter("llm.tokens.completion", completion_tokens, tags=tags)
        self.record_timing("llm.response_time", duration_ms, tags=tags)
        
        if success:
            self.increment_counter("llm.calls.success", tags=tags)
        else:
            self.increment_counter("llm.calls.error", tags=tags)
        
        if cost_usd > 0:
            self.increment_counter("llm.cost_usd", cost_usd, tags=tags)
        
        # Track detailed call history
        self.llm_call_history.append({
            "timestamp": datetime.utcnow(),
            "model": model,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "duration_ms": duration_ms,
            "success": success,
            "cost_usd": cost_usd,
            "session_id": session_id
        })
        
        # Update session tracking
        if session_id and session_id in self.session_metrics:
            self.session_metrics[session_id]["llm_calls"] += 1
    
    def record_error(self, error_type: str, stage: Optional[str] = None, critical: bool = False):
        """Record error occurrence"""
        tags = {"error_type": error_type}
        if stage:
            tags["stage"] = stage
        
        self.increment_counter("errors.total", tags=tags)
        
        if critical:
            self.increment_counter("errors.critical", tags=tags)
    
    def record_prompt_usage(self, stage: str, template_version: str, customer_tier: str):
        """Record prompt usage metrics"""
        key = f"prompt_usage_{stage}_{template_version}_{customer_tier}"
        self.increment_counter(key)
        
        # Track current usage stats
        current_time = time.time()
        if "prompt_usage_stats" not in self.gauges:
            self.gauges["prompt_usage_stats"] = {}
        
        self.gauges["prompt_usage_stats"][stage] = {
            "last_used": current_time,
            "template_version": template_version,
            "customer_tier": customer_tier
        }
    
    def record_prompt_effectiveness(self, stage: str, template_version: str, success: bool, confidence_score: float, human_override: bool = False):
        """Record prompt effectiveness metrics"""
        # Track success rate
        success_key = f"prompt_success_{stage}_{template_version}"
        total_key = f"prompt_total_{stage}_{template_version}"
        
        self.increment_counter(total_key)
        if success:
            self.increment_counter(success_key)
        
        # Track confidence scores
        confidence_key = f"prompt_confidence_{stage}"
        if confidence_key not in self.timings:
            self.timings[confidence_key] = []
        self.timings[confidence_key].append(confidence_score)
        
        # Keep only last 100 confidence scores for moving average
        if len(self.timings[confidence_key]) > 100:
            self.timings[confidence_key] = self.timings[confidence_key][-100:]
        
        # Track human override rate
        if human_override:
            override_key = f"prompt_human_override_{stage}"
            self.increment_counter(override_key)
    
    def get_current_metrics(self) -> AgentMetrics:
        """Get current aggregated metrics"""
        
        # Calculate success rates by stage
        stage_success_rates = {}
        stage_avg_durations = {}
        stage_error_counts = {}
        
        for stage_name, metrics in self.stage_metrics.items():
            executions = self.counters.get(f"stage.{stage_name}.executions", 0)
            successes = self.counters.get(f"stage.{stage_name}.success", 0)
            errors = self.counters.get(f"stage.{stage_name}.errors", 0)
            
            if executions > 0:
                stage_success_rates[stage_name] = successes / executions
            
            if metrics["durations"]:
                stage_avg_durations[stage_name] = sum(metrics["durations"]) / len(metrics["durations"])
            
            stage_error_counts[stage_name] = int(errors)
        
        # Calculate LLM metrics
        total_llm_calls = self.counters.get("llm.calls.total", 0)
        successful_llm_calls = self.counters.get("llm.calls.success", 0)
        total_tokens = self.counters.get("llm.tokens.prompt", 0) + self.counters.get("llm.tokens.completion", 0)
        
        avg_llm_time = 0.0
        if self.timings.get("llm.response_time"):
            avg_llm_time = sum(self.timings["llm.response_time"]) / len(self.timings["llm.response_time"])
        
        # Calculate session metrics
        total_sessions = self.counters.get("total_sessions", 0)
        successful_sessions = self.counters.get("successful_sessions", 0)
        failed_sessions = self.counters.get("failed_sessions", 0)
        
        avg_session_duration = 0.0
        if self.timings.get("session_duration"):
            avg_session_duration = sum(self.timings["session_duration"]) / len(self.timings["session_duration"])
        
        return AgentMetrics(
            total_sessions=int(total_sessions),
            successful_sessions=int(successful_sessions),
            failed_sessions=int(failed_sessions),
            average_session_duration_ms=avg_session_duration,
            stage_success_rates=stage_success_rates,
            stage_average_durations=stage_avg_durations,
            stage_error_counts=stage_error_counts,
            total_llm_calls=int(total_llm_calls),
            successful_llm_calls=int(successful_llm_calls),
            total_tokens_used=int(total_tokens),
            average_llm_response_time_ms=avg_llm_time,
            llm_cost_estimate_usd=self.counters.get("llm.cost_usd", 0.0),
            active_sessions=len(self.active_sessions),
            error_rate=self.counters.get("errors.total", 0) / max(total_sessions, 1),
            critical_errors=int(self.counters.get("errors.critical", 0))
        )
    
    def get_stage_performance_report(self) -> Dict[str, Dict[str, Any]]:
        """Get detailed stage performance report"""
        report = {}
        
        for stage_name in self.stage_metrics.keys():
            executions = self.counters.get(f"stage.{stage_name}.executions", 0)
            successes = self.counters.get(f"stage.{stage_name}.success", 0)
            errors = self.counters.get(f"stage.{stage_name}.errors", 0)
            durations = self.stage_metrics[stage_name]["durations"]
            
            report[stage_name] = {
                "total_executions": int(executions),
                "successful_executions": int(successes),
                "failed_executions": int(errors),
                "success_rate": successes / max(executions, 1),
                "average_duration_ms": sum(durations) / len(durations) if durations else 0,
                "min_duration_ms": min(durations) if durations else 0,
                "max_duration_ms": max(durations) if durations else 0,
                "total_duration_ms": sum(durations)
            }
        
        return report


# Global metrics collector instance
_metrics_collector: Optional[MetricsCollector] = None


def get_metrics_collector() -> MetricsCollector:
    """Get or create global metrics collector"""
    global _metrics_collector
    
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    
    return _metrics_collector
