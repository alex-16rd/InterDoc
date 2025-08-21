from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from ..database import Base

class Tenant(Base):
    """租户模型"""
    __tablename__ = "tenants"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    domain = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text)
    settings = Column(JSON, default=dict)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # 关系
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    rooms = relationship("Room", back_populates="tenant", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Tenant(id={self.id}, name='{self.name}', domain='{self.domain}')>"
    
    def to_dict(self):
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "domain": self.domain,
            "description": self.description,
            "settings": self.settings or {},
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
    
    @property
    def user_count(self):
        """获取用户数量"""
        return len(self.users) if self.users else 0
    
    @property
    def room_count(self):
        """获取房间数量"""
        return len(self.rooms) if self.rooms else 0
    
    def get_setting(self, key: str, default=None):
        """获取设置值"""
        if not self.settings:
            return default
        return self.settings.get(key, default)
    
    def set_setting(self, key: str, value):
        """设置配置值"""
        if not self.settings:
            self.settings = {}
        self.settings[key] = value
    
    def is_feature_enabled(self, feature: str) -> bool:
        """检查功能是否启用"""
        features = self.get_setting("features", {})
        return features.get(feature, False)
    
    def get_max_users(self) -> int:
        """获取最大用户数限制"""
        return self.get_setting("max_users", 1000)
    
    def get_max_rooms(self) -> int:
        """获取最大房间数限制"""
        return self.get_setting("max_rooms", 100)
    
    def can_create_user(self) -> bool:
        """检查是否可以创建新用户"""
        return self.user_count < self.get_max_users()
    
    def can_create_room(self) -> bool:
        """检查是否可以创建新房间"""
        return self.room_count < self.get_max_rooms()