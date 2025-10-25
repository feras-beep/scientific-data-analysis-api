from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""

    # API Configuration
    api_title: str = "Scientific Data Analysis API"
    api_version: str = "1.0.0"
    api_description: str = "Reproducible data analysis platform for scientific research"

    # Authentication
    api_key: str = "dev-api-key-change-in-production"
    claude_api_key: Optional[str] = None

    # Storage paths
    data_dir: str = "./data"
    datasets_dir: str = "./data/datasets"
    analyses_dir: str = "./data/analyses"
    visualizations_dir: str = "./data/visualizations"

    # Database
    database_url: str = "sqlite:///./scientific_data_analysis.db"

    # Analysis configuration
    default_alpha: float = 0.05
    default_random_seed: int = 42
    max_upload_size_mb: int = 100

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
