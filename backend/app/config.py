import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()

class Settings(BaseSettings):
    PROJECT_NAME: str = "AURA (Autonomous Understanding & Responsive Agent)"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = os.getenv("JWT_SECRET", "aura-development-secret-key-1234567890")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database URIs (Production PostgreSQL, default to local SQLite)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./aura.db")
    
    # Gemini configurations
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GOOGLE_GENAI_USE_ENTERPRISE: bool = False
    
    # RAG / Vector Database Path
    CHROMA_DB_PATH: str = os.getenv("CHROMA_DB_PATH", "./chroma_db")
    
    # Redis Cache Configurations
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", 6379))
    
    # MCP Configurations
    MCP_SERVER_COMMAND: str = "python"
    MCP_SERVER_SCRIPT: str = "backend/app/mcp/server.py"

    class Config:
        env_file = ".env"

settings = Settings()
