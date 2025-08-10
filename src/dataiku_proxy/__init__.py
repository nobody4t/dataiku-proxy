"""
Dataiku DSS to Anthropic API Proxy

A FastAPI-based proxy server that translates Anthropic API calls to Dataiku DSS LLM Mesh.
"""

__version__ = "1.0.0"
__author__ = "Dataiku Proxy Team"
__description__ = "Proxy that translates Anthropic API calls to Dataiku DSS LLM Mesh"

from .core.config import settings
from .api.main import app

__all__ = ["settings", "app"]