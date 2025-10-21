"""
OpenAI-compatible tracing for Analytics Agent.

Traces agent execution including:
- Agent runs
- LLM generations
- Tool calls
- Handoffs
- Errors

Traces can be exported to OpenAI Traces dashboard or other backends.
"""

import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Literal
from contextlib import contextmanager
from contextvars import ContextVar
import logging

logger = logging.getLogger(__name__)

# Context variables to track current trace and span
current_trace: ContextVar[Optional['Trace']] = ContextVar('current_trace', default=None)
current_span: ContextVar[Optional['Span']] = ContextVar('current_span', default=None)


class Span:
    """Represents a single operation with start/end time."""
    
    def __init__(
        self,
        name: str,
        span_type: Literal["agent", "generation", "function", "custom"],
        trace_id: str,
        parent_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.span_id = f"span_{uuid.uuid4().hex[:16]}"
        self.name = name
        self.span_type = span_type
        self.trace_id = trace_id
        self.parent_id = parent_id
        self.metadata = metadata or {}
        
        self.started_at: Optional[datetime] = None
        self.ended_at: Optional[datetime] = None
        self.duration_ms: Optional[float] = None
        
        self.input_data: Optional[Dict[str, Any]] = None
        self.output_data: Optional[Dict[str, Any]] = None
        self.error: Optional[str] = None
        self.status: Literal["success", "error", "running"] = "running"
        
    def start(self):
        """Start the span."""
        self.started_at = datetime.now(timezone.utc)
        self.status = "running"
        logger.debug(f"Started span: {self.name} ({self.span_id})")
        
    def end(self, status: Literal["success", "error"] = "success", error: Optional[str] = None):
        """End the span."""
        self.ended_at = datetime.now(timezone.utc)
        self.status = status
        self.error = error
        
        if self.started_at and self.ended_at:
            self.duration_ms = (self.ended_at - self.started_at).total_seconds() * 1000
            
        logger.debug(
            f"Ended span: {self.name} ({self.span_id}) - "
            f"Duration: {self.duration_ms:.2f}ms, Status: {status}"
        )
        
    def set_input(self, data: Any):
        """Set input data for the span."""
        self.input_data = self._serialize(data)
        
    def set_output(self, data: Any):
        """Set output data for the span."""
        self.output_data = self._serialize(data)
        
    def _serialize(self, data: Any) -> Dict[str, Any]:
        """Serialize data to dict."""
        if isinstance(data, dict):
            return data
        elif isinstance(data, (str, int, float, bool)):
            return {"value": data}
        else:
            return {"value": str(data)}
            
    def to_dict(self) -> Dict[str, Any]:
        """Convert span to dictionary."""
        return {
            "span_id": self.span_id,
            "name": self.name,
            "type": self.span_type,
            "trace_id": self.trace_id,
            "parent_id": self.parent_id,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "error": self.error,
            "input": self.input_data,
            "output": self.output_data,
            "metadata": self.metadata,
        }


class Trace:
    """Represents an end-to-end agent workflow."""
    
    def __init__(
        self,
        workflow_name: str,
        trace_id: Optional[str] = None,
        group_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.trace_id = trace_id or f"trace_{uuid.uuid4().hex}"
        self.workflow_name = workflow_name
        self.group_id = group_id
        self.metadata = metadata or {}
        
        self.spans: List[Span] = []
        self.started_at: Optional[datetime] = None
        self.ended_at: Optional[datetime] = None
        self.duration_ms: Optional[float] = None
        self.status: Literal["success", "error", "running"] = "running"
        
    def start(self):
        """Start the trace."""
        self.started_at = datetime.now(timezone.utc)
        self.status = "running"
        logger.info(f"Started trace: {self.workflow_name} ({self.trace_id})")
        
    def end(self, status: Literal["success", "error"] = "success"):
        """End the trace."""
        self.ended_at = datetime.now(timezone.utc)
        self.status = status
        
        if self.started_at and self.ended_at:
            self.duration_ms = (self.ended_at - self.started_at).total_seconds() * 1000
            
        logger.info(
            f"Ended trace: {self.workflow_name} ({self.trace_id}) - "
            f"Duration: {self.duration_ms:.2f}ms, Spans: {len(self.spans)}, Status: {status}"
        )
        
    def add_span(self, span: Span):
        """Add a span to this trace."""
        self.spans.append(span)
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert trace to dictionary."""
        return {
            "trace_id": self.trace_id,
            "workflow_name": self.workflow_name,
            "group_id": self.group_id,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "metadata": self.metadata,
            "spans": [span.to_dict() for span in self.spans],
        }
        
    def export_json(self) -> str:
        """Export trace as JSON string."""
        return json.dumps(self.to_dict(), indent=2)


@contextmanager
def trace(
    workflow_name: str,
    trace_id: Optional[str] = None,
    group_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
):
    """
    Create and manage a trace context.
    
    Usage:
        with trace("Agent workflow") as t:
            # Your code here
            # Spans created inside will be part of this trace
    """
    # Check if we're already in a trace
    existing_trace = current_trace.get()
    if existing_trace:
        # We're already in a trace, just use it
        yield existing_trace
        return
        
    # Create new trace
    t = Trace(workflow_name, trace_id, group_id, metadata)
    t.start()
    
    # Set as current trace
    token = current_trace.set(t)
    
    try:
        yield t
    except Exception as e:
        t.end(status="error")
        logger.error(f"Trace {t.trace_id} failed: {e}")
        raise
    else:
        t.end(status="success")
    finally:
        # Reset context
        current_trace.reset(token)
        
        # Export trace (could be sent to OpenAI or other backend)
        try:
            _export_trace(t)
        except Exception as e:
            logger.error(f"Failed to export trace: {e}")


@contextmanager
def span(
    name: str,
    span_type: Literal["agent", "generation", "function", "custom"] = "custom",
    metadata: Optional[Dict[str, Any]] = None
):
    """
    Create and manage a span context.
    
    Usage:
        with span("Function call", span_type="function") as s:
            s.set_input({"arg": "value"})
            result = my_function()
            s.set_output(result)
    """
    # Get current trace
    t = current_trace.get()
    if not t:
        # No active trace, create a temporary one
        logger.warning(f"Creating span '{name}' outside of trace context")
        with trace("Ad-hoc trace") as t:
            with span(name, span_type, metadata) as s:
                yield s
        return
    
    # Get parent span
    parent = current_span.get()
    parent_id = parent.span_id if parent else None
    
    # Create span
    s = Span(name, span_type, t.trace_id, parent_id, metadata)
    s.start()
    t.add_span(s)
    
    # Set as current span
    token = current_span.set(s)
    
    try:
        yield s
    except Exception as e:
        s.end(status="error", error=str(e))
        raise
    else:
        s.end(status="success")
    finally:
        current_span.reset(token)


def _export_trace(t: Trace):
    """
    Export trace to storage/backend.
    
    By default, logs to file. Could be extended to send to:
    - OpenAI Traces dashboard
    - Weights & Biases
    - Arize Phoenix
    - Custom backend
    """
    # For now, write to log file
    trace_data = t.to_dict()
    
    # Log summary
    logger.info(
        f"TRACE_EXPORT: {t.workflow_name} | "
        f"Duration: {t.duration_ms:.2f}ms | "
        f"Spans: {len(t.spans)} | "
        f"Status: {t.status} | "
        f"ID: {t.trace_id}"
    )
    
    # Log detailed trace data at debug level
    logger.debug(f"TRACE_DATA: {json.dumps(trace_data)}")
    
    # TODO: Send to OpenAI Traces API or other backend
    # This would require:
    # 1. OpenAI API endpoint for traces
    # 2. Proper authentication
    # 3. Async batching for performance


# Helper functions for common span types
@contextmanager
def agent_span(agent_name: str, metadata: Optional[Dict[str, Any]] = None):
    """Create an agent execution span."""
    with span(f"Agent: {agent_name}", span_type="agent", metadata=metadata) as s:
        yield s


@contextmanager
def generation_span(model: str, metadata: Optional[Dict[str, Any]] = None):
    """Create an LLM generation span."""
    with span(f"Generation: {model}", span_type="generation", metadata=metadata) as s:
        yield s


@contextmanager
def function_span(function_name: str, metadata: Optional[Dict[str, Any]] = None):
    """Create a function/tool call span."""
    with span(f"Function: {function_name}", span_type="function", metadata=metadata) as s:
        yield s


def get_current_trace() -> Optional[Trace]:
    """Get the current active trace."""
    return current_trace.get()


def get_current_span() -> Optional[Span]:
    """Get the current active span."""
    return current_span.get()




