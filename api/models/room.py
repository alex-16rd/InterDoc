from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from ..database import Base

class RoomType(str, enum.Enum):
    """房间类型枚举"""
    PUBLIC = "public"
    PRIVATE = "private"
    DIRECT = "direct"
    GROUP = "group"

class RoomMemberRole(str, enum.Enum):
    """房间成员角色枚举"""
    OWNER = "owner"
    ADMIN = "admin"
    MODERATOR = "moderator"
    MEMBER = "member"
    GUEST = "guest"

class Room(Base):
    """房间模型"""
    __tablename__ = "rooms"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    type = Column(Enum(RoomType), default=RoomType.PUBLIC, nullable=False)
    avatar_url = Column(String(500))
    settings = Column(Text)  # JSON string for room settings
    max_members = Column(Integer, default=100)
    is_active = Column(Boolean, default=True, nullable=False)
    is_archived = Column(Boolean, default=False, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # 关系
    tenant = relationship("Tenant", back_populates="rooms")
    creator = relationship("User", foreign_keys=[created_by], back_populates="created_rooms")
    members = relationship("RoomMember", back_populates="room", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="room", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Room(id={self.id}, name='{self.name}', type='{self.type}')>"
    
    def to_dict(self, include_members=False, include_stats=False):
        """转换为字典"""
        data = {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "name": self.name,
            "description": self.description,
            "type": self.type.value if self.type else None,
            "avatar_url": self.avatar_url,
            "settings": self.settings,
            "max_members": self.max_members,
            "is_active": self.is_active,
            "is_archived": self.is_archived,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_members:
            data["members"] = [member.to_dict() for member in self.members if member.is_active]
        
        if include_stats:
            data["member_count"] = self.member_count
            data["message_count"] = self.message_count
            data["online_member_count"] = self.online_member_count
        
        return data
    
    @property
    def member_count(self) -> int:
        """获取活跃成员数量"""
        return len([m for m in self.members if m.is_active]) if self.members else 0
    
    @property
    def message_count(self) -> int:
        """获取消息数量"""
        return len(self.messages) if self.messages else 0
    
    @property
    def online_member_count(self) -> int:
        """获取在线成员数量"""
        if not self.members:
            return 0
        
        count = 0
        for member in self.members:
            if member.is_active and member.user and member.user.is_online:
                count += 1
        return count
    
    @property
    def is_full(self) -> bool:
        """检查房间是否已满"""
        return self.member_count >= self.max_members
    
    def can_user_join(self, user) -> bool:
        """检查用户是否可以加入房间"""
        if not self.is_active or self.is_archived:
            return False
        
        if self.is_full:
            return False
        
        # 检查用户是否已经是成员
        if self.is_user_member(user.id):
            return False
        
        # 私有房间需要邀请
        if self.type == RoomType.PRIVATE:
            return False
        
        # 直接消息房间不能手动加入
        if self.type == RoomType.DIRECT:
            return False
        
        return True
    
    def is_user_member(self, user_id: int) -> bool:
        """检查用户是否为房间成员"""
        for member in self.members:
            if member.user_id == user_id and member.is_active:
                return True
        return False
    
    def get_user_membership(self, user_id: int):
        """获取用户的成员关系"""
        for member in self.members:
            if member.user_id == user_id:
                return member
        return None
    
    def can_user_send_messages(self, user_id: int) -> bool:
        """检查用户是否可以发送消息"""
        membership = self.get_user_membership(user_id)
        if not membership or not membership.is_active:
            return False
        
        return membership.can_send_messages
    
    def can_user_manage(self, user_id: int) -> bool:
        """检查用户是否可以管理房间"""
        membership = self.get_user_membership(user_id)
        if not membership or not membership.is_active:
            return False
        
        return membership.role in [RoomMemberRole.OWNER, RoomMemberRole.ADMIN]

class RoomMember(Base):
    """房间成员模型"""
    __tablename__ = "room_members"
    
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role = Column(Enum(RoomMemberRole), default=RoomMemberRole.MEMBER, nullable=False)
    can_send_messages = Column(Boolean, default=True, nullable=False)
    can_invite_users = Column(Boolean, default=False, nullable=False)
    can_manage_messages = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_muted = Column(Boolean, default=False, nullable=False)
    muted_until = Column(DateTime(timezone=True))
    joined_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    left_at = Column(DateTime(timezone=True))
    last_read_at = Column(DateTime(timezone=True))
    
    # 唯一约束：一个用户在一个房间中只能有一个成员记录
    __table_args__ = (UniqueConstraint('room_id', 'user_id', name='uq_room_user'),)
    
    # 关系
    room = relationship("Room", back_populates="members")
    user = relationship("User", back_populates="room_memberships")
    
    def __repr__(self):
        return f"<RoomMember(room_id={self.room_id}, user_id={self.user_id}, role='{self.role}')>"
    
    def to_dict(self, include_user=True):
        """转换为字典"""
        data = {
            "id": self.id,
            "room_id": self.room_id,
            "user_id": self.user_id,
            "role": self.role.value if self.role else None,
            "can_send_messages": self.can_send_messages,
            "can_invite_users": self.can_invite_users,
            "can_manage_messages": self.can_manage_messages,
            "is_active": self.is_active,
            "is_muted": self.is_muted,
            "muted_until": self.muted_until.isoformat() if self.muted_until else None,
            "joined_at": self.joined_at.isoformat() if self.joined_at else None,
            "left_at": self.left_at.isoformat() if self.left_at else None,
            "last_read_at": self.last_read_at.isoformat() if self.last_read_at else None
        }
        
        if include_user and self.user:
            data["user"] = self.user.to_public_dict()
        
        return data
    
    @property
    def is_owner(self) -> bool:
        """检查是否为房间所有者"""
        return self.role == RoomMemberRole.OWNER
    
    @property
    def is_admin(self) -> bool:
        """检查是否为房间管理员"""
        return self.role in [RoomMemberRole.OWNER, RoomMemberRole.ADMIN]
    
    @property
    def can_moderate(self) -> bool:
        """检查是否有管理权限"""
        return self.role in [RoomMemberRole.OWNER, RoomMemberRole.ADMIN, RoomMemberRole.MODERATOR]
    
    @property
    def is_currently_muted(self) -> bool:
        """检查当前是否被禁言"""
        if not self.is_muted:
            return False
        
        if not self.muted_until:
            return True
        
        from datetime import datetime
        return datetime.utcnow() < self.muted_until
    
    def can_perform_action(self, action: str) -> bool:
        """检查是否可以执行指定操作"""
        if not self.is_active:
            return False
        
        if action == "send_messages":
            return self.can_send_messages and not self.is_currently_muted
        elif action == "invite_users":
            return self.can_invite_users
        elif action == "manage_messages":
            return self.can_manage_messages
        elif action == "moderate":
            return self.can_moderate
        
        return False
    
    def leave_room(self):
        """离开房间"""
        from datetime import datetime
        self.is_active = False
        self.left_at = datetime.utcnow()
    
    def rejoin_room(self):
        """重新加入房间"""
        self.is_active = True
        self.left_at = None
    
    def mute(self, until=None):
        """禁言用户"""
        self.is_muted = True
        self.muted_until = until
    
    def unmute(self):
        """解除禁言"""
        self.is_muted = False
        self.muted_until = None
    
    def update_last_read(self):
        """更新最后阅读时间"""
        from datetime import datetime
        self.last_read_at = datetime.utcnow()