from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from datetime import datetime

class RoomCreateRequest(BaseModel):
    """创建房间请求模式"""
    name: str = Field(..., min_length=1, max_length=100, description="房间名称")
    description: Optional[str] = Field(None, max_length=500, description="房间描述")
    room_type: str = Field("public", description="房间类型")
    max_members: int = Field(100, ge=2, le=1000, description="最大成员数")
    password: Optional[str] = Field(None, description="房间密码（私有房间）")
    
    @validator('name')
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError('房间名称不能为空')
        return v.strip()
    
    @validator('room_type')
    def validate_room_type(cls, v):
        if v not in ["public", "private", "direct", "group"]:
            raise ValueError('房间类型必须是 public、private、direct 或 group')
        return v
    
    @validator('password')
    def validate_password(cls, v, values):
        if values.get('room_type') == 'private' and not v:
            raise ValueError('私有房间必须设置密码')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "name": "技术讨论",
                "description": "技术相关话题讨论",
                "room_type": "public",
                "max_members": 100,
                "password": None
            }
        }

class RoomUpdateRequest(BaseModel):
    """更新房间请求模式"""
    name: Optional[str] = Field(None, min_length=1, max_length=100, description="房间名称")
    description: Optional[str] = Field(None, max_length=500, description="房间描述")
    room_type: Optional[str] = Field(None, description="房间类型")
    max_members: Optional[int] = Field(None, ge=2, le=1000, description="最大成员数")
    password: Optional[str] = Field(None, description="房间密码")
    is_active: Optional[bool] = Field(None, description="是否激活")
    
    @validator('name')
    def validate_name(cls, v):
        if v is not None and not v.strip():
            raise ValueError('房间名称不能为空')
        return v.strip() if v else v
    
    @validator('room_type')
    def validate_room_type(cls, v):
        if v is not None and v not in ["public", "private", "direct", "group"]:
            raise ValueError('房间类型必须是 public、private、direct 或 group')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "name": "更新的房间名称",
                "description": "更新的房间描述",
                "room_type": "public",
                "max_members": 150,
                "is_active": True
            }
        }

class RoomSearchRequest(BaseModel):
    """房间搜索请求模式"""
    query: Optional[str] = Field(None, description="搜索关键词")
    room_type: Optional[str] = Field(None, description="房间类型筛选")
    is_active: Optional[bool] = Field(None, description="激活状态筛选")
    page: int = Field(1, ge=1, description="页码")
    size: int = Field(20, ge=1, le=100, description="每页数量")
    
    class Config:
        schema_extra = {
            "example": {
                "query": "技术",
                "room_type": "public",
                "is_active": True,
                "page": 1,
                "size": 20
            }
        }

class RoomJoinRequest(BaseModel):
    """加入房间请求模式"""
    password: Optional[str] = Field(None, description="房间密码（私有房间需要）")
    
    class Config:
        schema_extra = {
            "example": {
                "password": "room_password"
            }
        }

class RoomMemberUpdateRequest(BaseModel):
    """更新房间成员请求模式"""
    role: Optional[str] = Field(None, description="成员角色")
    can_send_messages: Optional[bool] = Field(None, description="是否可以发送消息")
    is_muted: Optional[bool] = Field(None, description="是否被禁言")
    
    @validator('role')
    def validate_role(cls, v):
        if v is not None and v not in ["owner", "admin", "moderator", "member", "guest"]:
            raise ValueError('角色必须是 owner、admin、moderator、member 或 guest')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "role": "moderator",
                "can_send_messages": True,
                "is_muted": False
            }
        }

class RoomInfo(BaseModel):
    """房间信息模式"""
    id: int
    tenant_id: int
    name: str
    description: Optional[str] = None
    room_type: str
    max_members: int
    is_active: bool
    created_by: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

class RoomBasicInfo(BaseModel):
    """房间基本信息模式（用于列表展示）"""
    id: int
    name: str
    description: Optional[str] = None
    room_type: str
    max_members: int
    member_count: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

class RoomMemberInfo(BaseModel):
    """房间成员信息模式"""
    user_id: int
    display_name: str
    avatar_url: Optional[str] = None
    role: str
    can_send_messages: bool
    is_muted: bool
    joined_at: datetime
    last_active_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

class RoomResponse(BaseModel):
    """房间响应模式"""
    success: bool = Field(default=True, description="请求是否成功")
    message: str = Field(..., description="响应消息")
    data: Optional[Dict[str, Any]] = Field(None, description="房间数据")
    
    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "message": "房间操作成功",
                "data": {
                    "id": 1,
                    "name": "技术讨论",
                    "description": "技术相关话题讨论",
                    "room_type": "public",
                    "max_members": 100,
                    "is_active": True,
                    "created_at": "2024-01-01T00:00:00",
                    "updated_at": "2024-01-01T00:00:00"
                }
            }
        }

class RoomListResponse(BaseModel):
    """房间列表响应模式"""
    rooms: List[Dict[str, Any]] = Field(..., description="房间列表")
    total: int = Field(..., description="总数量")
    page: int = Field(..., description="当前页码")
    size: int = Field(..., description="每页数量")
    pages: int = Field(..., description="总页数")
    
    class Config:
        schema_extra = {
            "example": {
                "rooms": [
                    {
                        "id": 1,
                        "name": "技术讨论",
                        "description": "技术相关话题讨论",
                        "room_type": "public",
                        "max_members": 100,
                        "member_count": 25,
                        "is_active": True,
                        "is_member": True,
                        "latest_message": {
                            "content": "最新消息内容",
                            "sender_name": "发送者",
                            "created_at": "2024-01-01T00:00:00"
                        },
                        "created_at": "2024-01-01T00:00:00"
                    }
                ],
                "total": 1,
                "page": 1,
                "size": 20,
                "pages": 1
            }
        }

class RoomInfoResponse(BaseModel):
    """房间详细信息响应模式"""
    success: bool = Field(default=True, description="请求是否成功")
    message: str = Field(..., description="响应消息")
    data: Optional[Dict[str, Any]] = Field(None, description="房间详细数据")
    
    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "message": "获取房间信息成功",
                "data": {
                    "id": 1,
                    "name": "技术讨论",
                    "description": "技术相关话题讨论",
                    "room_type": "public",
                    "max_members": 100,
                    "member_count": 25,
                    "is_active": True,
                    "user_role": "member",
                    "can_send_messages": True,
                    "members": [
                        {
                            "user_id": 1,
                            "display_name": "用户1",
                            "avatar_url": "https://example.com/avatar1.jpg",
                            "role": "owner",
                            "can_send_messages": True,
                            "is_muted": False,
                            "joined_at": "2024-01-01T00:00:00"
                        }
                    ],
                    "created_at": "2024-01-01T00:00:00",
                    "updated_at": "2024-01-01T00:00:00"
                }
            }
        }

class RoomMemberResponse(BaseModel):
    """房间成员响应模式"""
    members: List[Dict[str, Any]] = Field(..., description="成员列表")
    total: int = Field(..., description="总数量")
    page: int = Field(..., description="当前页码")
    size: int = Field(..., description="每页数量")
    pages: int = Field(..., description="总页数")
    
    class Config:
        schema_extra = {
            "example": {
                "members": [
                    {
                        "user_id": 1,
                        "display_name": "用户1",
                        "avatar_url": "https://example.com/avatar1.jpg",
                        "role": "owner",
                        "can_send_messages": True,
                        "is_muted": False,
                        "joined_at": "2024-01-01T00:00:00",
                        "last_active_at": "2024-01-01T12:00:00"
                    }
                ],
                "total": 1,
                "page": 1,
                "size": 50,
                "pages": 1
            }
        }

class RoomStatsResponse(BaseModel):
    """房间统计响应模式"""
    total_rooms: int = Field(..., description="总房间数")
    active_rooms: int = Field(..., description="活跃房间数")
    new_rooms_today: int = Field(..., description="今日新增房间数")
    type_distribution: Dict[str, int] = Field(..., description="房间类型分布")
    avg_members: float = Field(..., description="平均成员数")
    
    class Config:
        schema_extra = {
            "example": {
                "total_rooms": 50,
                "active_rooms": 45,
                "new_rooms_today": 3,
                "type_distribution": {
                    "public": 30,
                    "private": 15,
                    "group": 5
                },
                "avg_members": 25.5
            }
        }