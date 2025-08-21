from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from ..database import Base

class UserRole(str, enum.Enum):
    """用户角色枚举"""
    ADMIN = "admin"
    MODERATOR = "moderator"
    USER = "user"
    GUEST = "guest"

class UserStatus(str, enum.Enum):
    """用户状态枚举"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING = "pending"

class User(Base):
    """用户模型"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    email = Column(String(255), nullable=False, index=True)
    display_name = Column(String(100), nullable=False)
    password_hash = Column(String(255), nullable=False)
    avatar_url = Column(String(500))
    bio = Column(Text)
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
    status = Column(Enum(UserStatus), default=UserStatus.ACTIVE, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    last_login_at = Column(DateTime(timezone=True))
    last_seen_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # 关系
    tenant = relationship("Tenant", back_populates="users")
    created_rooms = relationship("Room", foreign_keys="Room.created_by", back_populates="creator")
    room_memberships = relationship("RoomMember", back_populates="user", cascade="all, delete-orphan")
    sent_messages = relationship("Message", foreign_keys="Message.sender_id", back_populates="sender")
    message_reads = relationship("MessageRead", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', display_name='{self.display_name}')>"
    
    def to_dict(self, include_sensitive=False):
        """转换为字典"""
        data = {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "email": self.email,
            "display_name": self.display_name,
            "avatar_url": self.avatar_url,
            "bio": self.bio,
            "role": self.role.value if self.role else None,
            "status": self.status.value if self.status else None,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "last_seen_at": self.last_seen_at.isoformat() if self.last_seen_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_sensitive:
            data["password_hash"] = self.password_hash
            
        return data
    
    def to_public_dict(self):
        """转换为公开字典（不包含敏感信息）"""
        return {
            "id": self.id,
            "display_name": self.display_name,
            "avatar_url": self.avatar_url,
            "bio": self.bio,
            "role": self.role.value if self.role else None,
            "status": self.status.value if self.status else None,
            "is_active": self.is_active,
            "last_seen_at": self.last_seen_at.isoformat() if self.last_seen_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
    
    @property
    def is_admin(self) -> bool:
        """检查是否为管理员"""
        return self.role == UserRole.ADMIN
    
    @property
    def is_moderator(self) -> bool:
        """检查是否为版主"""
        return self.role in [UserRole.ADMIN, UserRole.MODERATOR]
    
    @property
    def can_moderate(self) -> bool:
        """检查是否有管理权限"""
        return self.is_moderator and self.is_active
    
    @property
    def is_online(self) -> bool:
        """检查用户是否在线（5分钟内有活动）"""
        if not self.last_seen_at:
            return False
        
        from datetime import datetime, timedelta
        return datetime.utcnow() - self.last_seen_at < timedelta(minutes=5)
    
    def can_access_room(self, room) -> bool:
        """检查用户是否可以访问房间"""
        # 管理员可以访问所有房间
        if self.is_admin:
            return True
        
        # 检查是否为房间成员
        for membership in self.room_memberships:
            if membership.room_id == room.id and membership.is_active:
                return True
        
        # 公开房间所有人都可以访问
        if room.type == "public":
            return True
        
        return False
    
    def can_send_message_to_room(self, room) -> bool:
        """检查用户是否可以在房间发送消息"""
        if not self.is_active or self.status != UserStatus.ACTIVE:
            return False
        
        if not self.can_access_room(room):
            return False
        
        # 检查房间是否允许发送消息
        if not room.is_active:
            return False
        
        # 检查用户在房间中的权限
        for membership in self.room_memberships:
            if membership.room_id == room.id:
                return membership.can_send_messages
        
        # 公开房间默认允许发送消息
        if room.type == "public":
            return True
        
        return False
    
    def get_room_membership(self, room_id: int):
        """获取用户在指定房间的成员关系"""
        for membership in self.room_memberships:
            if membership.room_id == room_id:
                return membership
        return None
    
    def update_last_seen(self):
        """更新最后活跃时间"""
        from datetime import datetime
        self.last_seen_at = datetime.utcnow()
    
    def update_last_login(self):
        """更新最后登录时间"""
        from datetime import datetime
        self.last_login_at = datetime.utcnow()
        self.update_last_seen()