"""fbcheck: a local-first pre-publish risk checker for Facebook content.

Advisory only. It is not Meta's system and cannot predict Meta's decisions.
"""
__version__ = "0.1.0"
from .model import Finding, Report, GREEN, YELLOW, RED  # noqa: F401
from .core import check  # noqa: F401
