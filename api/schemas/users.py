from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field, validator
from datetime import datetime

class UserCreateRequest(BaseModel):
    """创建用户请求模式"""
    email: EmailStr = Field(..., description="用户邮箱")
    display_name: str = Field(..., min_length=2, max_length=50, description="显示名称")
    password: str = Field(..., min_length=8, description="用户密码")
    role: Optional[str] = Field("user", description="用户角色")
    
    @validator('display_name')
    def validate_display_name(cls, v):
        if not v.strip():
            raise ValueError('显示名称不能为空')
        return v.strip()
    
    @validator('role')
    def validate_role(cls, v):
        if v not in ["user", "moderator", "admin"]:
            raise ValueError('角色必须是 user、moderator 或 admin')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "email": "newuser@example.com",
                "display_name": "新用户",
                "password": "SecurePass123!",
                "role": "user"
            }
        }

class UserUpdateRequest(BaseModel):
    """更新用户请求模式"""
    display_name: Optional[str] = Field(None, min_length=2, max_length=50, description="显示名称")
    avatar_url: Optional[str] = Field(None, description="头像URL")
    bio: Optional[str] = Field(None, max_length=500, description="个人简介")
    role: Optional[str] = Field(None, description="用户角色")
    status: Optional[str] = Field(None, description="用户状态")
    is_active: Optional[bool] = Field(None, description="是否激活")
    
    @validator('display_name')
    def validate_display_name(cls, v):
        if v is not None and not v.strip():
            raise ValueError('显示名称不能为空')
        return v.strip() if v else v
    
    @validator('role')
    def validate_role(cls, v):
        if v is not None and v not in ["user", "moderator", "admin"]:
            raise ValueError('角色必须是 user、moderator 或 admin')
        return v
    
    @validator('status')
    def validate_status(cls, v):
        if v is not None and v not in ["active", "inactive", "suspended"]:
            raise ValueError('状态必须是 active、inactive 或 suspended')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "display_name": "更新的用户名",
                "avatar_url": "https://example.com/avatar.jpg",
                "bio": "这是我的个人简介",
                "role": "user",
                "status": "active",
                "is_active": True
            }
        }

class UserSearchRequest(BaseModel):
    """用户搜索请求模式"""
    query: Optional[str] = Field(None, description="搜索关键词")
    role: Optional[str] = Field(None, description="角色筛选")
    status: Optional[str] = Field(None, description="状态筛选")
    is_active: Optional[bool] = Field(None, description="激活状态筛选")
    page: int = Field(1, ge=1, description="页码")
    size: int = Field(20, ge=1, le=100, description="每页数量")
    
    class Config:
        schema_extra = {
            "example": {
                "query": "用户名",
                "role": "user",
                "status": "active",
                "is_active": True,
                "page": 1,
                "size": 20
            }
        }

class UserInviteRequest(BaseModel):
    """邀请用户请求模式"""
    email: EmailStr = Field(..., description="邀请邮箱")
    role: str = Field("user", description="用户角色")
    message: Optional[str] = Field(None, max_length=500, description="邀请消息")
    
    @validator('role')
    def validate_role(cls, v):
        if v not in ["user", "moderator"]:
            raise ValueError('邀请角色只能是 user 或 moderator')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "email": "invite@example.com",
                "role": "user",
                "message": "欢迎加入我们的团队！"
            }
        }

class UserInfo(BaseModel):
    """用户信息模式"""
    id: int
    tenant_id: int
    email: str
    display_name: str
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    role: str
    status: str
    is_active: bool
    is_verified: bool
    last_login_at: Optional[datetime] = None
    last_active_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

class UserBasicInfo(BaseModel):
    """用户基本信息模式（用于公开展示）"""
    id: int
    display_name: str
    avatar_url: Optional[str] = None
    role: str
    status: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

class UserResponse(BaseModel):
    """用户响应模式"""
    success: bool = Field(default=True, description="请求是否成功")
    message: str = Field(..., description="响应消息")
    data: Optional[Dict[str, Any]] = Field(None, description="用户数据")
    
    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "message": "获取用户信息成功",
                "data": {
                    "id": 1,
                    "tenant_id": 1,
                    "email": "user@example.com",
                    "display_name": "用户",
                    "role": "user",
                    "status": "active",
                    "is_active": True,
                    "is_verified": True,
                    "created_at": "2024-01-01T00:00:00",
                    "updated_at": "2024-01-01T00:00:00"
                }
            }
        }

class UserListResponse(BaseModel):
    """用户列表响应模式"""
    users: List[Dict[str, Any]] = Field(..., description="用户列表")
    total: int = Field(..., description="总数量")
    page: int = Field(..., description="当前页码")
    size: int = Field(..., description="每页数量")
    pages: int = Field(..., description="总页数")
    
    class Config:
        schema_extra = {
            "example": {
                "users": [
                    {
                        "id": 1,
                        "display_name": "用户1",
                        "email": "user1@example.com",
                        "role": "user",
                        "status": "active",
                        "is_active": True,
                        "created_at": "2024-01-01T00:00:00"
                    },
                    {
                        "id": 2,
                        "display_name": "用户2",
                        "email": "user2@example.com",
                        "role": "moderator",
                        "status": "active",
                        "is_active": True,
                        "created_at": "2024-01-01T00:00:00"
                    }
                ],
                "total": 2,
                "page": 1,
                "size": 20,
                "pages": 1
            }
        }

class UserStatsResponse(BaseModel):
    """用户统计响应模式"""
    total_users: int = Field(..., description="总用户数")
    active_users: int = Field(..., description="活跃用户数")
    new_users_today: int = Field(..., description="今日新增用户数")
    online_users: int = Field(..., description="在线用户数")
    role_distribution: Dict[str, int] = Field(..., description="角色分布")
    status_distribution: Dict[str, int] = Field(..., description="状态分布")
    
    class Config:
        schema_extra = {
            "example": {
                "total_users": 100,
                "active_users": 85,
                "new_users_today": 5,
                "online_users": 20,
                "role_distribution": {
                    "user": 80,
                    "moderator": 15,
                    "admin": 5
                },
                "status_distribution": {
                    "active": 85,
                    "inactive": 10,
                    "suspended": 5
                }
            }
        }

class UserActivityLog(BaseModel):
    """用户活动日志模式"""
    id: int
    user_id: int
    action: str
    description: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

class UserActivityResponse(BaseModel):
    """用户活动响应模式"""
    activities: List[UserActivityLog] = Field(..., description="活动日志列表")
    total: int = Field(..., description="总数量")
    page: int = Field(..., description="当前页码")
    size: int = Field(..., description="每页数量")
    pages: int = Field(..., description="总页数")
    
    class Config:
        schema_extra = {
            "example": {
                "activities": [
                    {
                        "id": 1,
                        "user_id": 1,
                        "action": "login",
                        "description": "用户登录",
                        "ip_address": "192.168.1.1",
                        "created_at": "2024-01-01T00:00:00"
                    }
                ],
                "total": 1,
                "page": 1,
                "size": 20,
                "pages": 1
            }
        }