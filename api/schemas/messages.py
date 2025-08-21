from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, validator
from datetime import datetime
from enum import Enum

class MessageTypeEnum(str, Enum):
    """消息类型枚举"""
    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    AUDIO = "audio"
    VIDEO = "video"
    SYSTEM = "system"
    AI_RESPONSE = "ai_response"

class MessageCreateRequest(BaseModel):
    """创建消息请求"""
    content: str = Field(..., min_length=1, max_length=10000, description="消息内容")
    message_type: MessageTypeEnum = Field(default=MessageTypeEnum.TEXT, description="消息类型")
    parent_id: Optional[int] = Field(None, description="回复的消息ID")
    attachments: Optional[List[Dict[str, Any]]] = Field(None, description="附件列表")
    mentions: Optional[List[int]] = Field(None, description="提及的用户ID列表")
    
    @validator('content')
    def validate_content(cls, v):
        if not v or not v.strip():
            raise ValueError('消息内容不能为空')
        return v.strip()
    
    @validator('attachments')
    def validate_attachments(cls, v):
        if v is not None:
            for attachment in v:
                if not isinstance(attachment, dict):
                    raise ValueError('附件格式不正确')
                if 'url' not in attachment:
                    raise ValueError('附件必须包含URL')
        return v
    
    @validator('mentions')
    def validate_mentions(cls, v):
        if v is not None:
            if len(v) > 50:  # 限制提及用户数量
                raise ValueError('提及用户数量不能超过50个')
            if len(set(v)) != len(v):  # 检查重复
                raise ValueError('不能重复提及同一用户')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "content": "Hello, this is a test message!",
                "message_type": "text",
                "parent_id": None,
                "attachments": None,
                "mentions": [1, 2]
            }
        }

class MessageUpdateRequest(BaseModel):
    """更新消息请求"""
    content: Optional[str] = Field(None, min_length=1, max_length=10000, description="消息内容")
    attachments: Optional[List[Dict[str, Any]]] = Field(None, description="附件列表")
    
    @validator('content')
    def validate_content(cls, v):
        if v is not None and (not v or not v.strip()):
            raise ValueError('消息内容不能为空')
        return v.strip() if v else v
    
    class Config:
        schema_extra = {
            "example": {
                "content": "Updated message content",
                "attachments": None
            }
        }

class MessageSearchRequest(BaseModel):
    """消息搜索请求"""
    keyword: Optional[str] = Field(None, min_length=1, max_length=100, description="搜索关键词")
    message_type: Optional[MessageTypeEnum] = Field(None, description="消息类型")
    sender_id: Optional[int] = Field(None, description="发送者ID")
    start_date: Optional[datetime] = Field(None, description="开始日期")
    end_date: Optional[datetime] = Field(None, description="结束日期")
    has_attachments: Optional[bool] = Field(None, description="是否包含附件")
    is_pinned: Optional[bool] = Field(None, description="是否置顶")
    
    @validator('end_date')
    def validate_date_range(cls, v, values):
        if v and 'start_date' in values and values['start_date']:
            if v < values['start_date']:
                raise ValueError('结束日期不能早于开始日期')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "keyword": "hello",
                "message_type": "text",
                "sender_id": 1,
                "start_date": "2024-01-01T00:00:00Z",
                "end_date": "2024-12-31T23:59:59Z",
                "has_attachments": False,
                "is_pinned": False
            }
        }

class MessageSenderInfo(BaseModel):
    """消息发送者信息"""
    id: int = Field(..., description="用户ID")
    display_name: str = Field(..., description="显示名称")
    avatar_url: Optional[str] = Field(None, description="头像URL")
    
    class Config:
        schema_extra = {
            "example": {
                "id": 1,
                "display_name": "John Doe",
                "avatar_url": "https://example.com/avatar.jpg"
            }
        }

class MessageParentInfo(BaseModel):
    """父消息信息"""
    id: int = Field(..., description="消息ID")
    content: str = Field(..., description="消息内容（截取）")
    sender_name: str = Field(..., description="发送者名称")
    
    class Config:
        schema_extra = {
            "example": {
                "id": 123,
                "content": "This is the original message...",
                "sender_name": "Jane Smith"
            }
        }

class MessageInfo(BaseModel):
    """消息信息"""
    id: int = Field(..., description="消息ID")
    room_id: int = Field(..., description="房间ID")
    sender: MessageSenderInfo = Field(..., description="发送者信息")
    content: str = Field(..., description="消息内容")
    message_type: str = Field(..., description="消息类型")
    status: str = Field(..., description="消息状态")
    parent_id: Optional[int] = Field(None, description="父消息ID")
    parent_message: Optional[MessageParentInfo] = Field(None, description="父消息信息")
    attachments: Optional[List[Dict[str, Any]]] = Field(None, description="附件列表")
    mentions: Optional[List[int]] = Field(None, description="提及的用户ID列表")
    reactions: Optional[Dict[str, List[int]]] = Field(None, description="表情反应")
    is_edited: bool = Field(default=False, description="是否已编辑")
    is_pinned: bool = Field(default=False, description="是否置顶")
    is_read: Optional[bool] = Field(None, description="是否已读")
    edited_at: Optional[datetime] = Field(None, description="编辑时间")
    pinned_at: Optional[datetime] = Field(None, description="置顶时间")
    pinned_by: Optional[int] = Field(None, description="置顶操作者ID")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")
    replies: Optional[List['MessageInfo']] = Field(None, description="回复列表")
    
    class Config:
        schema_extra = {
            "example": {
                "id": 1,
                "room_id": 1,
                "sender": {
                    "id": 1,
                    "display_name": "John Doe",
                    "avatar_url": "https://example.com/avatar.jpg"
                },
                "content": "Hello, world!",
                "message_type": "text",
                "status": "sent",
                "parent_id": None,
                "parent_message": None,
                "attachments": None,
                "mentions": None,
                "reactions": {"👍": [1, 2], "❤️": [3]},
                "is_edited": False,
                "is_pinned": False,
                "is_read": True,
                "edited_at": None,
                "pinned_at": None,
                "pinned_by": None,
                "created_at": "2024-01-01T12:00:00Z",
                "updated_at": None,
                "replies": []
            }
        }

# 解决前向引用问题
MessageInfo.update_forward_refs()

class MessageBasicInfo(BaseModel):
    """消息基本信息"""
    id: int = Field(..., description="消息ID")
    content: str = Field(..., description="消息内容")
    message_type: str = Field(..., description="消息类型")
    sender_name: str = Field(..., description="发送者名称")
    created_at: datetime = Field(..., description="创建时间")
    is_pinned: bool = Field(default=False, description="是否置顶")
    
    class Config:
        schema_extra = {
            "example": {
                "id": 1,
                "content": "Hello, world!",
                "message_type": "text",
                "sender_name": "John Doe",
                "created_at": "2024-01-01T12:00:00Z",
                "is_pinned": False
            }
        }

class MessageResponse(BaseModel):
    """消息响应"""
    success: bool = Field(..., description="操作是否成功")
    message: str = Field(..., description="响应消息")
    data: Optional[Union[MessageInfo, Dict[str, Any]]] = Field(None, description="消息数据")
    
    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "message": "操作成功",
                "data": {
                    "id": 1,
                    "content": "Hello, world!"
                }
            }
        }

class MessageListResponse(BaseModel):
    """消息列表响应"""
    messages: List[MessageInfo] = Field(..., description="消息列表")
    total: int = Field(..., description="总数量")
    page: int = Field(..., description="当前页码")
    size: int = Field(..., description="每页数量")
    pages: int = Field(..., description="总页数")
    
    class Config:
        schema_extra = {
            "example": {
                "messages": [
                    {
                        "id": 1,
                        "room_id": 1,
                        "sender": {
                            "id": 1,
                            "display_name": "John Doe",
                            "avatar_url": "https://example.com/avatar.jpg"
                        },
                        "content": "Hello, world!",
                        "message_type": "text",
                        "status": "sent",
                        "created_at": "2024-01-01T12:00:00Z",
                        "is_read": True
                    }
                ],
                "total": 100,
                "page": 1,
                "size": 20,
                "pages": 5
            }
        }

class MessageStatsResponse(BaseModel):
    """消息统计响应"""
    total_messages: int = Field(..., description="总消息数")
    messages_today: int = Field(..., description="今日消息数")
    active_users_today: int = Field(..., description="今日活跃用户数")
    type_distribution: Dict[str, int] = Field(..., description="消息类型分布")
    avg_messages_per_day: float = Field(..., description="平均每日消息数")
    
    class Config:
        schema_extra = {
            "example": {
                "total_messages": 10000,
                "messages_today": 150,
                "active_users_today": 25,
                "type_distribution": {
                    "text": 8500,
                    "image": 1000,
                    "file": 300,
                    "audio": 150,
                    "video": 50
                },
                "avg_messages_per_day": 142.86
            }
        }

class FileUploadResponse(BaseModel):
    """文件上传响应"""
    url: str = Field(..., description="文件URL")
    filename: str = Field(..., description="文件名")
    content_type: str = Field(..., description="文件类型")
    size: int = Field(..., description="文件大小（字节）")
    
    class Config:
        schema_extra = {
            "example": {
                "url": "https://example.com/uploads/file.jpg",
                "filename": "image.jpg",
                "content_type": "image/jpeg",
                "size": 1024000
            }
        }

class ReactionRequest(BaseModel):
    """表情反应请求"""
    emoji: str = Field(..., min_length=1, max_length=10, description="表情符号")
    
    @validator('emoji')
    def validate_emoji(cls, v):
        # 简单的表情符号验证
        allowed_emojis = {
            '👍', '👎', '❤️', '😂', '😮', '😢', '😡', '🎉', '🔥', '💯',
            '👏', '🙏', '💪', '✨', '⭐', '🚀', '💡', '🎯', '🏆', '🎊'
        }
        if v not in allowed_emojis:
            raise ValueError(f'不支持的表情符号: {v}')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "emoji": "👍"
            }
        }

class PinMessageRequest(BaseModel):
    """置顶消息请求"""
    reason: Optional[str] = Field(None, max_length=200, description="置顶原因")
    
    class Config:
        schema_extra = {
            "example": {
                "reason": "重要公告"
            }
        }