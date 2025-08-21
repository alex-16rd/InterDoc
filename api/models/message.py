from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum, JSON, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from ..database import Base

class MessageType(str, enum.Enum):
    """消息类型枚举"""
    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    AUDIO = "audio"
    VIDEO = "video"
    SYSTEM = "system"
    AI_RESPONSE = "ai_response"

class MessageStatus(str, enum.Enum):
    """消息状态枚举"""
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"
    DELETED = "deleted"

class Message(Base):
    """消息模型"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=False, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey("messages.id"), nullable=True, index=True)  # 回复消息
    content = Column(Text, nullable=False)
    type = Column(Enum(MessageType), default=MessageType.TEXT, nullable=False)
    status = Column(Enum(MessageStatus), default=MessageStatus.SENT, nullable=False)
    metadata = Column(JSON)  # 存储文件信息、AI响应元数据等
    attachments = Column(JSON)  # 附件信息
    mentions = Column(JSON)  # @提及的用户ID列表
    reactions = Column(JSON)  # 表情反应
    is_edited = Column(Boolean, default=False, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)
    is_pinned = Column(Boolean, default=False, nullable=False)
    edited_at = Column(DateTime(timezone=True))
    deleted_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # 关系
    room = relationship("Room", back_populates="messages")
    sender = relationship("User", foreign_keys=[sender_id], back_populates="sent_messages")
    parent = relationship("Message", remote_side=[id], backref="replies")
    reads = relationship("MessageRead", back_populates="message", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Message(id={self.id}, room_id={self.room_id}, sender_id={self.sender_id}, type='{self.type}')>"
    
    def to_dict(self, include_sender=True, include_reads=False, include_replies=False):
        """转换为字典"""
        data = {
            "id": self.id,
            "room_id": self.room_id,
            "sender_id": self.sender_id,
            "parent_id": self.parent_id,
            "content": self.content if not self.is_deleted else "[消息已删除]",
            "type": self.type.value if self.type else None,
            "status": self.status.value if self.status else None,
            "metadata": self.metadata or {},
            "attachments": self.attachments or [],
            "mentions": self.mentions or [],
            "reactions": self.reactions or {},
            "is_edited": self.is_edited,
            "is_deleted": self.is_deleted,
            "is_pinned": self.is_pinned,
            "edited_at": self.edited_at.isoformat() if self.edited_at else None,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_sender and self.sender:
            data["sender"] = self.sender.to_public_dict()
        
        if include_reads:
            data["reads"] = [read.to_dict() for read in self.reads]
            data["read_count"] = len(self.reads)
        
        if include_replies and hasattr(self, 'replies'):
            data["replies"] = [reply.to_dict(include_sender=True) for reply in self.replies if not reply.is_deleted]
            data["reply_count"] = len([r for r in self.replies if not r.is_deleted])
        
        return data
    
    @property
    def read_count(self) -> int:
        """获取已读数量"""
        return len(self.reads) if self.reads else 0
    
    @property
    def reply_count(self) -> int:
        """获取回复数量"""
        if not hasattr(self, 'replies'):
            return 0
        return len([r for r in self.replies if not r.is_deleted])
    
    @property
    def reaction_count(self) -> int:
        """获取表情反应总数"""
        if not self.reactions:
            return 0
        return sum(len(users) for users in self.reactions.values())
    
    def is_read_by_user(self, user_id: int) -> bool:
        """检查是否被指定用户阅读"""
        for read in self.reads:
            if read.user_id == user_id:
                return True
        return False
    
    def can_be_edited_by_user(self, user_id: int) -> bool:
        """检查是否可以被指定用户编辑"""
        if self.is_deleted:
            return False
        
        # 只有发送者可以编辑消息
        if self.sender_id != user_id:
            return False
        
        # 系统消息不能编辑
        if self.type == MessageType.SYSTEM:
            return False
        
        # 检查编辑时间限制（例如：发送后15分钟内可编辑）
        from datetime import datetime, timedelta
        if datetime.utcnow() - self.created_at > timedelta(minutes=15):
            return False
        
        return True
    
    def can_be_deleted_by_user(self, user_id: int, user_role: str = None) -> bool:
        """检查是否可以被指定用户删除"""
        if self.is_deleted:
            return False
        
        # 发送者可以删除自己的消息
        if self.sender_id == user_id:
            return True
        
        # 管理员和版主可以删除任何消息
        if user_role in ["admin", "moderator"]:
            return True
        
        return False
    
    def add_reaction(self, user_id: int, emoji: str):
        """添加表情反应"""
        if not self.reactions:
            self.reactions = {}
        
        if emoji not in self.reactions:
            self.reactions[emoji] = []
        
        if user_id not in self.reactions[emoji]:
            self.reactions[emoji].append(user_id)
    
    def remove_reaction(self, user_id: int, emoji: str):
        """移除表情反应"""
        if not self.reactions or emoji not in self.reactions:
            return
        
        if user_id in self.reactions[emoji]:
            self.reactions[emoji].remove(user_id)
        
        # 如果没有用户对该表情有反应，删除该表情
        if not self.reactions[emoji]:
            del self.reactions[emoji]
    
    def add_mention(self, user_id: int):
        """添加用户提及"""
        if not self.mentions:
            self.mentions = []
        
        if user_id not in self.mentions:
            self.mentions.append(user_id)
    
    def edit_content(self, new_content: str):
        """编辑消息内容"""
        from datetime import datetime
        self.content = new_content
        self.is_edited = True
        self.edited_at = datetime.utcnow()
    
    def soft_delete(self):
        """软删除消息"""
        from datetime import datetime
        self.is_deleted = True
        self.deleted_at = datetime.utcnow()
        self.status = MessageStatus.DELETED
    
    def pin(self):
        """置顶消息"""
        self.is_pinned = True
    
    def unpin(self):
        """取消置顶"""
        self.is_pinned = False

class MessageRead(Base):
    """消息阅读记录模型"""
    __tablename__ = "message_reads"
    
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    read_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # 唯一约束：一个用户对一条消息只能有一个阅读记录
    __table_args__ = (UniqueConstraint('message_id', 'user_id', name='uq_message_user_read'),)
    
    # 关系
    message = relationship("Message", back_populates="reads")
    user = relationship("User", back_populates="message_reads")
    
    def __repr__(self):
        return f"<MessageRead(message_id={self.message_id}, user_id={self.user_id})>"
    
    def to_dict(self, include_user=False):
        """转换为字典"""
        data = {
            "id": self.id,
            "message_id": self.message_id,
            "user_id": self.user_id,
            "read_at": self.read_at.isoformat() if self.read_at else None
        }
        
        if include_user and self.user:
            data["user"] = self.user.to_public_dict()
        
        return data