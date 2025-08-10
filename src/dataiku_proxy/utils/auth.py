"""
Authentication and authorization module for the Dataiku-Anthropic proxy.
"""
import hashlib
import secrets
from typing import Optional, Dict, Any
from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


class AuthManager:
    """Manages authentication for the proxy"""
    
    def __init__(self):
        self.api_keys: Dict[str, Dict[str, Any]] = {}
        self.security = HTTPBearer()
    
    def add_api_key(
        self, 
        key: str, 
        name: str = "default", 
        permissions: Optional[Dict[str, Any]] = None
    ):
        """Add an API key to the allowed list"""
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        self.api_keys[key_hash] = {
            "name": name,
            "permissions": permissions or {},
            "created_at": None,
            "last_used": None
        }
    
    def verify_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        """Verify an API key and return key info if valid"""
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        return self.api_keys.get(key_hash)
    
    def generate_api_key(self, prefix: str = "dk-proxy") -> str:
        """Generate a new API key"""
        random_part = secrets.token_urlsafe(32)
        return f"{prefix}-{random_part}"
    
    async def get_current_key(
        self, 
        credentials: HTTPAuthorizationCredentials = Security(HTTPBearer())
    ) -> Dict[str, Any]:
        """FastAPI dependency to get current API key info"""
        if not credentials:
            raise HTTPException(
                status_code=401, 
                detail="Missing API key",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        key_info = self.verify_api_key(credentials.credentials)
        if not key_info:
            raise HTTPException(
                status_code=401, 
                detail="Invalid API key",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        return key_info


class ErrorHandler:
    """Handles various types of errors and converts them to appropriate HTTP responses"""
    
    @staticmethod
    def handle_dataiku_error(error: Exception) -> HTTPException:
        """Handle errors from Dataiku API calls"""
        error_msg = str(error).lower()
        
        if "authentication" in error_msg or "api key" in error_msg or "unauthorized" in error_msg:
            return HTTPException(
                status_code=401,
                detail="Dataiku authentication failed. Check your DSS API key."
            )
        elif "not found" in error_msg or "404" in error_msg:
            return HTTPException(
                status_code=404,
                detail="Dataiku resource not found. Check your project key or LLM ID."
            )
        elif "connection" in error_msg or "timeout" in error_msg:
            return HTTPException(
                status_code=503,
                detail="Cannot connect to Dataiku DSS. Check your configuration."
            )
        elif "rate limit" in error_msg or "429" in error_msg:
            return HTTPException(
                status_code=429,
                detail="Dataiku API rate limit exceeded."
            )
        else:
            return HTTPException(
                status_code=500,
                detail=f"Dataiku API error: {str(error)}"
            )
    
    @staticmethod
    def handle_translation_error(error: Exception) -> HTTPException:
        """Handle errors in format translation"""
        return HTTPException(
            status_code=400,
            detail=f"Request format error: {str(error)}"
        )
    
    @staticmethod
    def handle_validation_error(error: Exception) -> HTTPException:
        """Handle validation errors"""
        return HTTPException(
            status_code=422,
            detail=f"Validation error: {str(error)}"
        )
    
    @staticmethod
    def handle_generic_error(error: Exception) -> HTTPException:
        """Handle generic errors"""
        return HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(error)}"
        )


class ConfigValidator:
    """Validates configuration and setup"""
    
    @staticmethod
    def validate_dataiku_config() -> Dict[str, Any]:
        """Validate Dataiku configuration"""
        from ..core.config import settings
        
        issues = []
        warnings = []
        
        # Check required settings
        if not settings.dataiku_base_url:
            issues.append("DATAIKU_BASE_URL is required")
        
        if not settings.dataiku_project_key:
            issues.append("DATAIKU_PROJECT_KEY is required")
        
        if not settings.dataiku_api_key:
            issues.append("DATAIKU_API_KEY is required")
        
        # Check model mapping
        if not settings.model_mapping:
            warnings.append("No model mapping configured - requests will use original model names")
        
        # Check URL format
        if settings.dataiku_base_url and not settings.dataiku_base_url.startswith(('http://', 'https://')):
            issues.append("DATAIKU_BASE_URL must start with http:// or https://")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
            "config": {
                "base_url": settings.dataiku_base_url,
                "project_key": settings.dataiku_project_key,
                "has_api_key": bool(settings.dataiku_api_key),
                "model_mappings": len(settings.model_mapping),
                "openai_url": settings.dataiku_openai_base_url
            }
        }


# Global auth manager instance
auth_manager = AuthManager()

# Add a default API key for development (should be removed in production)
# auth_manager.add_api_key("dev-key-12345", "development")