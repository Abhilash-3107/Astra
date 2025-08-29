"""
Health monitoring and system status for customer support agent
"""

import asyncio
import psutil
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel

from .metrics import get_metrics_collector, MetricsCollector
from .logger import get_logger


class HealthStatus(str, Enum):
    """Health check status levels"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class HealthCheck(BaseModel):
    """Individual health check result"""
    name: str
    status: HealthStatus
    message: str
    timestamp: datetime
    details: Dict[str, Any] = {}
    response_time_ms: Optional[float] = None


class SystemHealth(BaseModel):
    """Overall system health status"""
    overall_status: HealthStatus
    timestamp: datetime
    uptime_seconds: float
    checks: List[HealthCheck]
    
    # System resources
    cpu_usage_percent: float
    memory_usage_percent: float
    memory_available_gb: float
    
    # Agent performance
    active_sessions: int
    success_rate_24h: float
    error_rate_24h: float
    average_response_time_ms: float


class MonitoringService:
    """Monitoring service for health checks and alerting"""
    
    def __init__(self, check_interval_seconds: int = 60):
        self.check_interval = check_interval_seconds
        self.start_time = datetime.utcnow()
        self.metrics_collector = get_metrics_collector()
        self.logger = get_logger("monitoring")
        
        # Health check registry
        self.health_checks: Dict[str, callable] = {}
        self._register_default_checks()
        
        # Alert thresholds
        self.thresholds = {
            "cpu_usage_percent": 80.0,
            "memory_usage_percent": 85.0,
            "error_rate": 0.1,  # 10%
            "response_time_ms": 5000.0,  # 5 seconds
            "success_rate": 0.95  # 95%
        }
        
        # Monitoring state
        self.is_monitoring = False
        self.monitoring_task: Optional[asyncio.Task] = None
        self.last_health_check: Optional[SystemHealth] = None
    
    def _register_default_checks(self):
        """Register default health checks"""
        self.health_checks = {
            "system_resources": self._check_system_resources,
            "agent_performance": self._check_agent_performance,
            "llm_connectivity": self._check_llm_connectivity,
            "memory_leaks": self._check_memory_leaks,
            "error_rates": self._check_error_rates,
            "response_times": self._check_response_times
        }
    
    async def _check_system_resources(self) -> HealthCheck:
        """Check system resource usage"""
        start_time = time.time()
        
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            status = HealthStatus.HEALTHY
            message = "System resources normal"
            
            if cpu_percent > self.thresholds["cpu_usage_percent"]:
                status = HealthStatus.WARNING
                message = f"High CPU usage: {cpu_percent:.1f}%"
            
            if memory.percent > self.thresholds["memory_usage_percent"]:
                status = HealthStatus.CRITICAL if memory.percent > 95 else HealthStatus.WARNING
                message = f"High memory usage: {memory.percent:.1f}%"
            
            details = {
                "cpu_usage_percent": cpu_percent,
                "memory_usage_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "memory_total_gb": memory.total / (1024**3)
            }
            
            response_time = (time.time() - start_time) * 1000
            
            return HealthCheck(
                name="system_resources",
                status=status,
                message=message,
                timestamp=datetime.utcnow(),
                details=details,
                response_time_ms=response_time
            )
            
        except Exception as e:
            return HealthCheck(
                name="system_resources",
                status=HealthStatus.CRITICAL,
                message=f"Failed to check system resources: {str(e)}",
                timestamp=datetime.utcnow(),
                details={"error": str(e)}
            )
    
    async def _check_agent_performance(self) -> HealthCheck:
        """Check agent performance metrics"""
        start_time = time.time()
        
        try:
            metrics = self.metrics_collector.get_current_metrics()
            
            status = HealthStatus.HEALTHY
            message = "Agent performance normal"
            
            # Check success rate
            if metrics.success_rate < self.thresholds["success_rate"]:
                status = HealthStatus.WARNING
                message = f"Low success rate: {metrics.success_rate:.2%}"
            
            # Check error rate
            if metrics.error_rate > self.thresholds["error_rate"]:
                status = HealthStatus.CRITICAL if metrics.error_rate > 0.2 else HealthStatus.WARNING
                message = f"High error rate: {metrics.error_rate:.2%}"
            
            details = {
                "total_sessions": metrics.total_sessions,
                "success_rate": metrics.success_rate,
                "error_rate": metrics.error_rate,
                "active_sessions": metrics.active_sessions,
                "average_session_duration_ms": metrics.average_session_duration_ms
            }
            
            response_time = (time.time() - start_time) * 1000
            
            return HealthCheck(
                name="agent_performance",
                status=status,
                message=message,
                timestamp=datetime.utcnow(),
                details=details,
                response_time_ms=response_time
            )
            
        except Exception as e:
            return HealthCheck(
                name="agent_performance",
                status=HealthStatus.CRITICAL,
                message=f"Failed to check agent performance: {str(e)}",
                timestamp=datetime.utcnow(),
                details={"error": str(e)}
            )
    
    async def _check_llm_connectivity(self) -> HealthCheck:
        """Check LLM service connectivity and performance"""
        start_time = time.time()
        
        try:
            from ..utils.llm_client import llm_client
            
            # Get client info
            client_info = llm_client.get_client_info()
            
            # Simple connectivity test
            if not client_info["configured"]:
                provider = client_info.get("provider", "unknown")
                message = f"{provider.title()} client not configured"
                return HealthCheck(
                    name="llm_connectivity",
                    status=HealthStatus.WARNING,
                    message=message,
                    timestamp=datetime.utcnow(),
                    details=client_info
                )
            
            metrics = self.metrics_collector.get_current_metrics()
            
            status = HealthStatus.HEALTHY
            message = "LLM connectivity normal"
            
            # Check LLM success rate
            if metrics.llm_success_rate < 0.95:
                status = HealthStatus.WARNING
                message = f"Low LLM success rate: {metrics.llm_success_rate:.2%}"
            
            # Check response times
            if metrics.average_llm_response_time_ms > self.thresholds["response_time_ms"]:
                status = HealthStatus.WARNING
                message = f"Slow LLM responses: {metrics.average_llm_response_time_ms:.0f}ms"
            
            details = {
                "provider": client_info["provider"],
                "model": client_info["model"],
                "azure_endpoint": client_info.get("azure_endpoint"),
                "azure_deployment": client_info.get("azure_deployment"),
                "total_calls": metrics.total_llm_calls,
                "success_rate": metrics.llm_success_rate,
                "average_response_time_ms": metrics.average_llm_response_time_ms,
                "total_tokens": metrics.total_tokens_used,
                "estimated_cost_usd": metrics.llm_cost_estimate_usd
            }
            
            response_time = (time.time() - start_time) * 1000
            
            return HealthCheck(
                name="llm_connectivity",
                status=status,
                message=message,
                timestamp=datetime.utcnow(),
                details=details,
                response_time_ms=response_time
            )
            
        except Exception as e:
            return HealthCheck(
                name="llm_connectivity",
                status=HealthStatus.CRITICAL,
                message=f"LLM connectivity check failed: {str(e)}",
                timestamp=datetime.utcnow(),
                details={"error": str(e)}
            )
    
    async def _check_memory_leaks(self) -> HealthCheck:
        """Check for potential memory leaks"""
        start_time = time.time()
        
        try:
            import gc
            
            # Force garbage collection
            gc.collect()
            
            # Get memory info
            process = psutil.Process()
            memory_info = process.memory_info()
            memory_percent = process.memory_percent()
            
            # Check active sessions vs memory growth
            active_sessions = len(self.metrics_collector.active_sessions)
            
            status = HealthStatus.HEALTHY
            message = "No memory leaks detected"
            
            # Simple heuristic: if memory usage is high but few active sessions
            if memory_percent > 50 and active_sessions < 5:
                status = HealthStatus.WARNING
                message = f"Potential memory leak: {memory_percent:.1f}% memory, {active_sessions} sessions"
            
            details = {
                "memory_rss_mb": memory_info.rss / (1024**2),
                "memory_vms_mb": memory_info.vms / (1024**2),
                "memory_percent": memory_percent,
                "active_sessions": active_sessions,
                "gc_objects": len(gc.get_objects())
            }
            
            response_time = (time.time() - start_time) * 1000
            
            return HealthCheck(
                name="memory_leaks",
                status=status,
                message=message,
                timestamp=datetime.utcnow(),
                details=details,
                response_time_ms=response_time
            )
            
        except Exception as e:
            return HealthCheck(
                name="memory_leaks",
                status=HealthStatus.WARNING,
                message=f"Memory leak check failed: {str(e)}",
                timestamp=datetime.utcnow(),
                details={"error": str(e)}
            )
    
    async def _check_error_rates(self) -> HealthCheck:
        """Check error rates and patterns"""
        start_time = time.time()
        
        try:
            metrics = self.metrics_collector.get_current_metrics()
            
            status = HealthStatus.HEALTHY
            message = "Error rates normal"
            
            if metrics.error_rate > self.thresholds["error_rate"]:
                if metrics.error_rate > 0.2:
                    status = HealthStatus.CRITICAL
                    message = f"Critical error rate: {metrics.error_rate:.2%}"
                else:
                    status = HealthStatus.WARNING
                    message = f"High error rate: {metrics.error_rate:.2%}"
            
            if metrics.critical_errors > 0:
                status = HealthStatus.CRITICAL
                message = f"Critical errors detected: {metrics.critical_errors}"
            
            details = {
                "error_rate": metrics.error_rate,
                "critical_errors": metrics.critical_errors,
                "stage_error_counts": metrics.stage_error_counts
            }
            
            response_time = (time.time() - start_time) * 1000
            
            return HealthCheck(
                name="error_rates",
                status=status,
                message=message,
                timestamp=datetime.utcnow(),
                details=details,
                response_time_ms=response_time
            )
            
        except Exception as e:
            return HealthCheck(
                name="error_rates",
                status=HealthStatus.CRITICAL,
                message=f"Error rate check failed: {str(e)}",
                timestamp=datetime.utcnow(),
                details={"error": str(e)}
            )
    
    async def _check_response_times(self) -> HealthCheck:
        """Check system response times"""
        start_time = time.time()
        
        try:
            metrics = self.metrics_collector.get_current_metrics()
            
            status = HealthStatus.HEALTHY
            message = "Response times normal"
            
            if metrics.average_session_duration_ms > self.thresholds["response_time_ms"]:
                status = HealthStatus.WARNING
                message = f"Slow response times: {metrics.average_session_duration_ms:.0f}ms"
            
            details = {
                "average_session_duration_ms": metrics.average_session_duration_ms,
                "average_llm_response_time_ms": metrics.average_llm_response_time_ms,
                "stage_durations": metrics.stage_average_durations
            }
            
            response_time = (time.time() - start_time) * 1000
            
            return HealthCheck(
                name="response_times",
                status=status,
                message=message,
                timestamp=datetime.utcnow(),
                details=details,
                response_time_ms=response_time
            )
            
        except Exception as e:
            return HealthCheck(
                name="response_times",
                status=HealthStatus.WARNING,
                message=f"Response time check failed: {str(e)}",
                timestamp=datetime.utcnow(),
                details={"error": str(e)}
            )
    
    async def run_health_checks(self) -> SystemHealth:
        """Run all health checks and return system health status"""
        
        self.logger.debug("Running health checks")
        
        # Run all health checks concurrently
        check_tasks = []
        for name, check_func in self.health_checks.items():
            task = asyncio.create_task(check_func())
            check_tasks.append(task)
        
        # Wait for all checks to complete
        health_checks = await asyncio.gather(*check_tasks, return_exceptions=True)
        
        # Process results
        valid_checks = []
        for i, result in enumerate(health_checks):
            if isinstance(result, Exception):
                # Handle check that failed with exception
                check_name = list(self.health_checks.keys())[i]
                valid_checks.append(HealthCheck(
                    name=check_name,
                    status=HealthStatus.CRITICAL,
                    message=f"Check failed with exception: {str(result)}",
                    timestamp=datetime.utcnow(),
                    details={"exception": str(result)}
                ))
            else:
                valid_checks.append(result)
        
        # Determine overall status
        overall_status = HealthStatus.HEALTHY
        for check in valid_checks:
            if check.status == HealthStatus.CRITICAL:
                overall_status = HealthStatus.CRITICAL
                break
            elif check.status == HealthStatus.WARNING and overall_status == HealthStatus.HEALTHY:
                overall_status = HealthStatus.WARNING
        
        # Get system metrics
        cpu_percent = psutil.cpu_percent()
        memory = psutil.virtual_memory()
        metrics = self.metrics_collector.get_current_metrics()
        
        uptime = (datetime.utcnow() - self.start_time).total_seconds()
        
        system_health = SystemHealth(
            overall_status=overall_status,
            timestamp=datetime.utcnow(),
            uptime_seconds=uptime,
            checks=valid_checks,
            cpu_usage_percent=cpu_percent,
            memory_usage_percent=memory.percent,
            memory_available_gb=memory.available / (1024**3),
            active_sessions=metrics.active_sessions,
            success_rate_24h=metrics.success_rate,
            error_rate_24h=metrics.error_rate,
            average_response_time_ms=metrics.average_session_duration_ms
        )
        
        self.last_health_check = system_health
        
        # Log health status
        self.logger.info(
            f"Health check completed",
            event_type="health_check",
            overall_status=overall_status.value,
            checks_passed=len([c for c in valid_checks if c.status == HealthStatus.HEALTHY]),
            checks_warning=len([c for c in valid_checks if c.status == HealthStatus.WARNING]),
            checks_critical=len([c for c in valid_checks if c.status == HealthStatus.CRITICAL])
        )
        
        return system_health
    
    async def start_monitoring(self):
        """Start continuous health monitoring"""
        if self.is_monitoring:
            return
        
        self.is_monitoring = True
        self.logger.info("Starting health monitoring", check_interval_seconds=self.check_interval)
        
        async def monitoring_loop():
            while self.is_monitoring:
                try:
                    health = await self.run_health_checks()
                    
                    # Log critical issues
                    if health.overall_status == HealthStatus.CRITICAL:
                        critical_checks = [c for c in health.checks if c.status == HealthStatus.CRITICAL]
                        self.logger.critical(
                            f"Critical health issues detected",
                            critical_checks=[c.name for c in critical_checks],
                            event_type="health_critical"
                        )
                    
                    await asyncio.sleep(self.check_interval)
                    
                except Exception as e:
                    self.logger.error(f"Monitoring loop error: {str(e)}", event_type="monitoring_error")
                    await asyncio.sleep(self.check_interval)
        
        self.monitoring_task = asyncio.create_task(monitoring_loop())
    
    async def stop_monitoring(self):
        """Stop health monitoring"""
        if not self.is_monitoring:
            return
        
        self.is_monitoring = False
        self.logger.info("Stopping health monitoring")
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
            self.monitoring_task = None
    
    def get_last_health_status(self) -> Optional[SystemHealth]:
        """Get the last health check result"""
        return self.last_health_check
    
    def set_threshold(self, metric: str, value: float):
        """Update health check threshold"""
        self.thresholds[metric] = value
        self.logger.info(f"Updated threshold: {metric} = {value}")
    
    def add_health_check(self, name: str, check_func: callable):
        """Add custom health check"""
        self.health_checks[name] = check_func
        self.logger.info(f"Added custom health check: {name}")


# Global monitoring service instance
_monitoring_service: Optional[MonitoringService] = None


def get_monitoring_service() -> MonitoringService:
    """Get or create global monitoring service"""
    global _monitoring_service
    
    if _monitoring_service is None:
        _monitoring_service = MonitoringService()
    
    return _monitoring_service
