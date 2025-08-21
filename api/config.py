from pydantic_settings import BaseSettings
from typing import List, Optional
import os
from functools import lru_cache

class Settings(BaseSettings):
    """应用配置类"""
    
    # 基础配置
    APP_NAME: str = "智能聊天平台"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = "sqlite:///./chat_platform.db"
    DATABASE_ECHO: bool = False
    
    # Redis 配置（用于缓存和会话）
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_PASSWORD: Optional[str] = None
    
    # JWT 配置
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS 配置
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173"
    ]
    
    # 信任主机配置
    TRUSTED_HOSTS: List[str] = ["localhost", "127.0.0.1"]
    
    # 文件上传配置
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_FILE_TYPES: List[str] = [
        "image/jpeg", "image/png", "image/gif", "image/webp",
        "application/pdf", "text/plain", "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ]
    UPLOAD_DIR: str = "uploads"
    
    # WebSocket 配置
    WS_HEARTBEAT_INTERVAL: int = 30  # 心跳间隔（秒）
    WS_MAX_CONNECTIONS_PER_USER: int = 5
    WS_MESSAGE_QUEUE_SIZE: int = 100
    
    # 限流配置
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60  # 秒
    
    # 邮件配置
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_USE_TLS: bool = True
    FROM_EMAIL: Optional[str] = None
    
    # LLM 配置
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-3.5-turbo"
    OPENAI_MAX_TOKENS: int = 1000
    OPENAI_TEMPERATURE: float = 0.7
    
    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-3-sonnet-20240229"
    
    # 系统限制
    MAX_ROOM_MEMBERS: int = 100
    MAX_MESSAGE_LENGTH: int = 4000
    MESSAGE_RETENTION_DAYS: int = 365
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_FILE: Optional[str] = None
    
    # 监控配置
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090
    
    # 缓存配置
    CACHE_TTL: int = 300  # 5分钟
    CACHE_MAX_SIZE: int = 1000
    
    # 安全配置
    BCRYPT_ROUNDS: int = 12
    SESSION_COOKIE_SECURE: bool = False
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "lax"
    
    # 多租户配置
    DEFAULT_TENANT_NAME: str = "默认租户"
    ENABLE_TENANT_ISOLATION: bool = True
    
    # 功能开关
    ENABLE_REGISTRATION: bool = True
    ENABLE_FILE_UPLOAD: bool = True
    ENABLE_LLM_INTEGRATION: bool = True
    ENABLE_EMAIL_NOTIFICATIONS: bool = False
    ENABLE_PUSH_NOTIFICATIONS: bool = False
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # 根据环境设置调试模式
        if self.ENVIRONMENT == "development":
            self.DEBUG = True
            self.DATABASE_ECHO = True
            self.LOG_LEVEL = "DEBUG"
        elif self.ENVIRONMENT == "production":
            self.DEBUG = False
            self.DATABASE_ECHO = False
            self.SESSION_COOKIE_SECURE = True
            self.TRUSTED_HOSTS = ["*"]  # 生产环境需要配置具体域名
        
        # 确保上传目录存在
        os.makedirs(self.UPLOAD_DIR, exist_ok=True)
    
    @property
    def database_url_sync(self) -> str:
        """同步数据库 URL"""
        if self.DATABASE_URL.startswith("sqlite"):
            return self.DATABASE_URL
        # 对于 PostgreSQL，将 postgresql+asyncpg 转换为 postgresql
        return self.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
    
    @property
    def is_development(self) -> bool:
        """是否为开发环境"""
        return self.ENVIRONMENT == "development"
    
    @property
    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.ENVIRONMENT == "production"
    
    def get_cors_origins(self) -> List[str]:
        """获取 CORS 允许的源"""
        if self.is_development:
            return self.ALLOWED_ORIGINS + ["*"]
        return self.ALLOWED_ORIGINS
    
    def get_database_config(self) -> dict:
        """获取数据库配置"""
        return {
            "url": self.DATABASE_URL,
            "echo": self.DATABASE_ECHO,
            "pool_size": 10,
            "max_overflow": 20,
            "pool_timeout": 30,
            "pool_recycle": 3600
        }
    
    def get_redis_config(self) -> dict:
        """获取 Redis 配置"""
        return {
            "url": self.REDIS_URL,
            "password": self.REDIS_PASSWORD,
            "decode_responses": True,
            "socket_timeout": 5,
            "socket_connect_timeout": 5,
            "retry_on_timeout": True
        }
    
    def get_jwt_config(self) -> dict:
        """获取 JWT 配置"""
        return {
            "secret_key": self.SECRET_KEY,
            "algorithm": self.ALGORITHM,
            "access_token_expire_minutes": self.ACCESS_TOKEN_EXPIRE_MINUTES,
            "refresh_token_expire_days": self.REFRESH_TOKEN_EXPIRE_DAYS
        }
    
    def get_file_upload_config(self) -> dict:
        """获取文件上传配置"""
        return {
            "max_file_size": self.MAX_FILE_SIZE,
            "allowed_file_types": self.ALLOWED_FILE_TYPES,
            "upload_dir": self.UPLOAD_DIR
        }
    
    def get_llm_config(self) -> dict:
        """获取 LLM 配置"""
        return {
            "openai": {
                "api_key": self.OPENAI_API_KEY,
                "model": self.OPENAI_MODEL,
                "max_tokens": self.OPENAI_MAX_TOKENS,
                "temperature": self.OPENAI_TEMPERATURE
            },
            "anthropic": {
                "api_key": self.ANTHROPIC_API_KEY,
                "model": self.ANTHROPIC_MODEL
            }
        }

@lru_cache()
def get_settings() -> Settings:
    """获取设置实例（单例模式）"""
    return Settings()

# 全局设置实例
settings = get_settings()