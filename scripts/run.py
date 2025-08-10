#!/usr/bin/env python3
"""
Simple runner script for the Dataiku-Anthropic proxy
"""
import uvicorn
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from dataiku_proxy.core.config import settings

if __name__ == "__main__":
    print(f"🚀 Starting Dataiku-Anthropic Proxy on {settings.proxy_host}:{settings.proxy_port}")
    print(f"🔗 Dataiku URL: {settings.dataiku_openai_base_url}")
    print("📖 Documentation: http://localhost:8000/docs")
    print("❤️  Health check: http://localhost:8000/health")
    print()
    
    uvicorn.run(
        "dataiku_proxy.api.main:app",
        host=settings.proxy_host,
        port=settings.proxy_port,
        reload=True,
        log_level="info"
    )