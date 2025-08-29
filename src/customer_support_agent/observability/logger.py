"""
Structured logging system for customer support agent
"""

import json
import logging
import sys
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional
from pydantic import BaseModel


class LogLevel(str, Enum):
    """Log levels"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogContext(BaseModel):
    """Structured log context"""
    timestamp: datetime
    level: LogLevel
    message: str
    stage: Optional[str] = None
    customer_id: Optional[str] = None
    session_id: Optional[str] = None
    execution_time_ms: Optional[float] = None
    error_details: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = {}


class StructuredLogger:
    """Structured logger with JSON output and contextual information"""
    
    def __init__(self, name: str, log_file: Optional[str] = None):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # Remove existing handlers
        self.logger.handlers.clear()
        
        # Console handler with JSON formatting
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(self._create_json_formatter())
        self.logger.addHandler(console_handler)
        
        # File handler if specified
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.FileHandler(log_path)
            file_handler.setFormatter(self._create_json_formatter())
            self.logger.addHandler(file_handler)
    
    def _create_json_formatter(self) -> logging.Formatter:
        """Create JSON formatter for structured logging"""
        
        class JSONFormatter(logging.Formatter):
            def format(self, record):
                log_entry = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "level": record.levelname,
                    "logger": record.name,
                    "message": record.getMessage(),
                    "module": record.module,
                    "function": record.funcName,
                    "line": record.lineno
                }
                
                # Add custom context if available
                if hasattr(record, 'context'):
                    log_entry.update(record.context)
                
                return json.dumps(log_entry)
        
        return JSONFormatter()
    
    def _log_with_context(
        self, 
        level: LogLevel, 
        message: str,
        stage: Optional[str] = None,
        customer_id: Optional[str] = None,
        session_id: Optional[str] = None,
        execution_time_ms: Optional[float] = None,
        error_details: Optional[Dict[str, Any]] = None,
        **metadata
    ):
        """Internal method to log with structured context"""
        
        context = {
            "stage": stage,
            "customer_id": customer_id,
            "session_id": session_id,
            "execution_time_ms": execution_time_ms,
            "error_details": error_details,
            "metadata": metadata
        }
        
        # Remove None values
        context = {k: v for k, v in context.items() if v is not None}
        
        # Create log record with context
        extra = {"context": context}
        
        if level == LogLevel.DEBUG:
            self.logger.debug(message, extra=extra)
        elif level == LogLevel.INFO:
            self.logger.info(message, extra=extra)
        elif level == LogLevel.WARNING:
            self.logger.warning(message, extra=extra)
        elif level == LogLevel.ERROR:
            self.logger.error(message, extra=extra)
        elif level == LogLevel.CRITICAL:
            self.logger.critical(message, extra=extra)
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self._log_with_context(LogLevel.DEBUG, message, **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        self._log_with_context(LogLevel.INFO, message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        self._log_with_context(LogLevel.WARNING, message, **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error message"""
        self._log_with_context(LogLevel.ERROR, message, **kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log critical message"""
        self._log_with_context(LogLevel.CRITICAL, message, **kwargs)
    
    def stage_start(self, stage: str, customer_id: str, session_id: str, **metadata):
        """Log stage start"""
        self.info(
            f"Stage {stage} started",
            stage=stage,
            customer_id=customer_id,
            session_id=session_id,
            event_type="stage_start",
            **metadata
        )
    
    def stage_complete(
        self, 
        stage: str, 
        customer_id: str, 
        session_id: str, 
        execution_time_ms: float,
        **metadata
    ):
        """Log stage completion"""
        self.info(
            f"Stage {stage} completed successfully",
            stage=stage,
            customer_id=customer_id,
            session_id=session_id,
            execution_time_ms=execution_time_ms,
            event_type="stage_complete",
            **metadata
        )
    
    def stage_error(
        self, 
        stage: str, 
        customer_id: str, 
        session_id: str, 
        error: Exception,
        execution_time_ms: Optional[float] = None,
        **metadata
    ):
        """Log stage error"""
        self.error(
            f"Stage {stage} failed: {str(error)}",
            stage=stage,
            customer_id=customer_id,
            session_id=session_id,
            execution_time_ms=execution_time_ms,
            error_details={
                "type": type(error).__name__,
                "message": str(error),
                "traceback": str(error.__traceback__) if error.__traceback__ else None
            },
            event_type="stage_error",
            **metadata
        )
    
    def llm_call(
        self, 
        model: str, 
        prompt_tokens: int, 
        completion_tokens: int,
        execution_time_ms: float,
        success: bool,
        customer_id: Optional[str] = None,
        session_id: Optional[str] = None,
        **metadata
    ):
        """Log LLM API call"""
        self.info(
            f"LLM call to {model} - {'success' if success else 'failed'}",
            customer_id=customer_id,
            session_id=session_id,
            execution_time_ms=execution_time_ms,
            event_type="llm_call",
            llm_model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            success=success,
            **metadata
        )


# Global logger instance
_logger_instance: Optional[StructuredLogger] = None


def get_logger(name: str = "customer_support_agent", log_file: Optional[str] = None) -> StructuredLogger:
    """Get or create structured logger instance"""
    global _logger_instance
    
    if _logger_instance is None:
        log_path = log_file or "logs/agent.log"
        _logger_instance = StructuredLogger(name, log_path)
    
    return _logger_instance
