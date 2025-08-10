import json
import os
from typing import Dict
from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    # Dataiku DSS Configuration
    dataiku_base_url: str = Field(..., env="DATAIKU_BASE_URL")
    dataiku_project_key: str = Field(..., env="DATAIKU_PROJECT_KEY")
    dataiku_api_key: str = Field(..., env="DATAIKU_API_KEY")
    
    # Proxy Configuration
    proxy_host: str = Field("0.0.0.0", env="PROXY_HOST")
    proxy_port: int = Field(8000, env="PROXY_PORT")
    
    # Model Mapping
    model_mapping_raw: str = Field('{}', env="MODEL_MAPPING")
    
    class Config:
        env_file = ".env"
    
    @property
    def model_mapping(self) -> Dict[str, str]:
        """Parse model mapping from JSON string"""
        try:
            return json.loads(self.model_mapping_raw)
        except json.JSONDecodeError:
            return {}
    
    @property
    def dataiku_openai_base_url(self) -> str:
        """Construct Dataiku OpenAI-compatible base URL"""
        return f"{self.dataiku_base_url}/public/api/projects/{self.dataiku_project_key}/llms/openai/v1"


settings = Settings()