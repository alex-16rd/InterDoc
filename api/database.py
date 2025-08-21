from sqlalchemy import create_engine, MetaData, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
import asyncio
from typing import Generator
import logging

from .config import settings

# 日志配置
logger = logging.getLogger(__name__)

# 数据库引擎配置
if settings.DATABASE_URL.startswith("sqlite"):
    # SQLite 配置
    engine = create_engine(
        settings.DATABASE_URL,
        echo=settings.DATABASE_ECHO,
        connect_args={
            "check_same_thread": False,
            "timeout": 20
        },
        poolclass=StaticPool,
    )
else:
    # PostgreSQL 配置
    engine = create_engine(
        settings.database_url_sync,
        echo=settings.DATABASE_ECHO,
        pool_size=10,
        max_overflow=20,
        pool_timeout=30,
        pool_recycle=3600,
    )

# 会话工厂
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# 基础模型类
Base = declarative_base()

# 元数据
metadata = MetaData()

# SQLite 外键约束支持
if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        """为 SQLite 启用外键约束"""
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA cache_size=1000")
        cursor.execute("PRAGMA temp_store=MEMORY")
        cursor.close()

def get_db() -> Generator[Session, None, None]:
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"数据库会话错误: {e}")
        db.rollback()
        raise
    finally:
        db.close()

def get_db_session() -> Session:
    """获取数据库会话（同步版本）"""
    return SessionLocal()

async def init_db():
    """初始化数据库"""
    try:
        # 导入所有模型以确保它们被注册
        from .models import tenant, user, room, message
        
        logger.info("正在创建数据库表...")
        
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        
        logger.info("数据库表创建完成")
        
        # 创建默认数据
        await create_default_data()
        
        logger.info("数据库初始化完成")
        
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
        raise

async def create_default_data():
    """创建默认数据"""
    try:
        from .models.tenant import Tenant
        from .models.user import User
        from .models.room import Room
        from .utils.security import get_password_hash
        
        db = get_db_session()
        
        try:
            # 检查是否已存在默认租户
            default_tenant = db.query(Tenant).filter(
                Tenant.name == settings.DEFAULT_TENANT_NAME
            ).first()
            
            if not default_tenant:
                # 创建默认租户
                default_tenant = Tenant(
                    name=settings.DEFAULT_TENANT_NAME,
                    domain="localhost",
                    settings={
                        "max_rooms": 100,
                        "max_users": 1000,
                        "features": {
                            "file_upload": True,
                            "llm_integration": True,
                            "custom_themes": True
                        }
                    },
                    is_active=True
                )
                db.add(default_tenant)
                db.flush()  # 获取 ID
                
                logger.info(f"创建默认租户: {default_tenant.name}")
                
                # 创建默认管理员用户
                admin_user = User(
                    tenant_id=default_tenant.id,
                    email="admin@localhost",
                    display_name="系统管理员",
                    password_hash=get_password_hash("admin123"),
                    role="admin",
                    is_active=True
                )
                db.add(admin_user)
                db.flush()
                
                logger.info(f"创建默认管理员用户: {admin_user.email}")
                
                # 创建默认聊天室
                default_room = Room(
                    tenant_id=default_tenant.id,
                    name="大厅",
                    description="欢迎来到智能聊天平台！这里是默认的公共聊天室。",
                    type="public",
                    created_by=admin_user.id,
                    is_active=True
                )
                db.add(default_room)
                
                logger.info(f"创建默认聊天室: {default_room.name}")
                
                # 提交事务
                db.commit()
                
                logger.info("默认数据创建完成")
            else:
                logger.info("默认数据已存在，跳过创建")
                
        except Exception as e:
            db.rollback()
            logger.error(f"创建默认数据失败: {e}")
            raise
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"创建默认数据时发生错误: {e}")
        raise

def drop_all_tables():
    """删除所有表（仅用于开发和测试）"""
    if settings.is_production:
        raise RuntimeError("生产环境不允许删除所有表")
    
    logger.warning("正在删除所有数据库表...")
    Base.metadata.drop_all(bind=engine)
    logger.warning("所有数据库表已删除")

def reset_database():
    """重置数据库（仅用于开发和测试）"""
    if settings.is_production:
        raise RuntimeError("生产环境不允许重置数据库")
    
    logger.warning("正在重置数据库...")
    drop_all_tables()
    asyncio.run(init_db())
    logger.warning("数据库重置完成")

def check_database_connection() -> bool:
    """检查数据库连接"""
    try:
        db = get_db_session()
        # 执行简单查询测试连接
        db.execute("SELECT 1")
        db.close()
        return True
    except Exception as e:
        logger.error(f"数据库连接检查失败: {e}")
        return False

def get_database_info() -> dict:
    """获取数据库信息"""
    try:
        db = get_db_session()
        
        # 获取数据库版本信息
        if settings.DATABASE_URL.startswith("sqlite"):
            result = db.execute("SELECT sqlite_version()")
            version = result.fetchone()[0]
            db_type = "SQLite"
        else:
            result = db.execute("SELECT version()")
            version = result.fetchone()[0]
            db_type = "PostgreSQL"
        
        db.close()
        
        return {
            "type": db_type,
            "version": version,
            "url": settings.DATABASE_URL.split("@")[-1] if "@" in settings.DATABASE_URL else settings.DATABASE_URL,
            "echo": settings.DATABASE_ECHO,
            "connection_status": "connected"
        }
    except Exception as e:
        logger.error(f"获取数据库信息失败: {e}")
        return {
            "type": "unknown",
            "version": "unknown",
            "url": "unknown",
            "echo": settings.DATABASE_ECHO,
            "connection_status": "error",
            "error": str(e)
        }