"""
Reporting services package.

This package provides report generation capabilities:
- PDF report generation with professional formatting
- HTML report generation for web display
- Export utilities for various formats
"""

from backend.services.reporting.report_generator import ReportGenerator

__all__ = ["ReportGenerator"]
