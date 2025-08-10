"""Command-line interface for the Dataiku-Anthropic proxy."""

import argparse
import sys
from typing import Optional

import uvicorn

from .core.config import settings


def main(argv: Optional[list] = None) -> int:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Dataiku-Anthropic Proxy Server",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  dataiku-proxy                    # Start with default settings
  dataiku-proxy --host 0.0.0.0    # Listen on all interfaces
  dataiku-proxy --port 9000       # Use custom port
  dataiku-proxy --reload          # Enable auto-reload for development
        """
    )
    
    parser.add_argument(
        "--host",
        default=settings.proxy_host,
        help=f"Host to bind to (default: {settings.proxy_host})"
    )
    
    parser.add_argument(
        "--port",
        type=int,
        default=settings.proxy_port,
        help=f"Port to bind to (default: {settings.proxy_port})"
    )
    
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["critical", "error", "warning", "info", "debug"],
        default="info",
        help="Log level (default: info)"
    )
    
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of worker processes (default: 1)"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version=f"dataiku-proxy 1.0.0"
    )
    
    if argv is None:
        argv = sys.argv[1:]
    
    args = parser.parse_args(argv)
    
    print(f"🚀 Starting Dataiku-Anthropic Proxy on {args.host}:{args.port}")
    print(f"🔗 Dataiku URL: {settings.dataiku_openai_base_url}")
    print(f"📖 Documentation: http://{args.host}:{args.port}/docs")
    print(f"❤️  Health check: http://{args.host}:{args.port}/health")
    print()
    
    try:
        uvicorn.run(
            "dataiku_proxy.api.main:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
            log_level=args.log_level,
            workers=args.workers if not args.reload else 1
        )
        return 0
    except KeyboardInterrupt:
        print("\n👋 Shutting down gracefully...")
        return 0
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())