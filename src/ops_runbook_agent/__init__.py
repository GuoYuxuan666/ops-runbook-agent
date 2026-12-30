"""Ops Runbook Agent: read-only incident triage from operations logs."""

from .engine import IncidentReport, analyze

__all__ = ["IncidentReport", "analyze"]
__version__ = "0.1.0"
