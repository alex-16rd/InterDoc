from typing import Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field, validator
from datetime import datetime

class LoginRequest(BaseModel):
    """登录请求模式"""
    email: EmailStr = Field(..., description="用户邮箱")
    password: str = Field(..., min_length=1, description="用户密码")
    tenant_id: Optional[int] = Field(None, description="租户ID（可选）")
    
    class Config:
        schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123!",
                "tenant_id": 1
            }
        }

class RegisterRequest(BaseModel):
    """注册请求模式"""
    email: EmailStr = Field(..., description="用户邮箱")
    password: str = Field(..., min_length=8, description="用户密码")
    display_name: str = Field(..., min_length=2, max_length=50, description="显示名称")
    tenant_id: Optional[int] = Field(None, description="租户ID（可选）")
    
    @validator('display_name')
    def validate_display_name(cls, v):
        if not v.strip():
            raise ValueError('显示名称不能为空')
        return v.strip()
    
    class Config:
        schema_extra = {
            "example": {
                "email": "newuser@example.com",
                "password": "SecurePass123!",
                "display_name": "新用户",
                "tenant_id": 1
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

class TenantInfo(BaseModel):
    """租户信息模式"""
    id: int
    name: str
    domain: str
    description: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

class AuthResponse(BaseModel):
    """认证响应模式"""
    access_token: str = Field(..., description="访问令牌")
    refresh_token: str = Field(..., description="刷新令牌")
    token_type: str = Field(default="bearer", description="令牌类型")
    expires_in: int = Field(..., description="令牌过期时间（秒）")
    user: UserInfo = Field(..., description="用户信息")
    tenant: TenantInfo = Field(..., description="租户信息")
    
    class Config:
        schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 3600,
                "user": {
                    "id": 1,
                    "tenant_id": 1,
                    "email": "user@example.com",
                    "display_name": "用户",
                    "role": "user",
                    "status": "active",
                    "is_active": True,
                    "is_verified": True
                },
                "tenant": {
                    "id": 1,
                    "name": "默认租户",
                    "domain": "default",
                    "is_active": True
                }
            }
        }

class RefreshTokenRequest(BaseModel):
    """刷新令牌请求模式"""
    refresh_token: str = Field(..., description="刷新令牌")
    
    class Config:
        schema_extra = {
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
            }
        }

class ChangePasswordRequest(BaseModel):
    """修改密码请求模式"""
    current_password: str = Field(..., description="当前密码")
    new_password: str = Field(..., min_length=8, description="新密码")
    
    class Config:
        schema_extra = {
            "example": {
                "current_password": "OldPass123!",
                "new_password": "NewSecurePass123!"
            }
        }

class ForgotPasswordRequest(BaseModel):
    """忘记密码请求模式"""
    email: EmailStr = Field(..., description="用户邮箱")
    
    class Config:
        schema_extra = {
            "example": {
                "email": "user@example.com"
            }
        }

class ResetPasswordRequest(BaseModel):
    """重置密码请求模式"""
    token: str = Field(..., description="重置令牌")
    new_password: str = Field(..., min_length=8, description="新密码")
    
    class Config:
        schema_extra = {
            "example": {
                "token": "reset_token_here",
                "new_password": "NewSecurePass123!"
            }
        }

class TokenPayload(BaseModel):
    """令牌载荷模式"""
    sub: str = Field(..., description="用户ID")
    tenant_id: str = Field(..., description="租户ID")
    exp: int = Field(..., description="过期时间戳")
    iat: int = Field(..., description="签发时间戳")
    type: str = Field(..., description="令牌类型")

class APIResponse(BaseModel):
    """通用API响应模式"""
    success: bool = Field(default=True, description="请求是否成功")
    message: str = Field(..., description="响应消息")
    data: Optional[Any] = Field(None, description="响应数据")
    
    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "message": "操作成功",
                "data": None
            }
        }

class ErrorResponse(BaseModel):
    """错误响应模式"""
    success: bool = Field(default=False, description="请求是否成功")
    message: str = Field(..., description="错误消息")
    error_code: Optional[str] = Field(None, description="错误代码")
    details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    
    class Config:
        schema_extra = {
            "example": {
                "success": False,
                "message": "请求失败",
                "error_code": "VALIDATION_ERROR",
                "details": {
                    "field": "email",
                    "issue": "邮箱格式无效"
                }
            }
        }