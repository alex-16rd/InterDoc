from datetime import datetime, timedelta
from typing import Optional, Union
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models.user import User

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer 认证
security = HTTPBearer()

def get_password_hash(password: str) -> str:
    """生成密码哈希"""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """创建访问令牌"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict) -> str:
    """创建刷新令牌"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> Optional[dict]:
    """验证令牌"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """获取当前用户"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        token = credentials.credentials
        payload = verify_token(token)
        
        if payload is None:
            raise credentials_exception
        
        user_id: int = payload.get("sub")
        tenant_id: int = payload.get("tenant_id")
        
        if user_id is None or tenant_id is None:
            raise credentials_exception
            
    except JWTError:
        raise credentials_exception
    
    # 从数据库获取用户
    user = db.query(User).filter(
        User.id == user_id,
        User.tenant_id == tenant_id,
        User.is_active == True
    ).first()
    
    if user is None:
        raise credentials_exception
    
    # 更新最后活跃时间
    user.update_last_seen()
    db.commit()
    
    return user

def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """获取当前活跃用户"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户账户已被禁用"
        )
    return current_user

def get_current_admin_user(current_user: User = Depends(get_current_active_user)) -> User:
    """获取当前管理员用户"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，需要管理员权限"
        )
    return current_user

def get_current_moderator_user(current_user: User = Depends(get_current_active_user)) -> User:
    """获取当前版主用户"""
    if not current_user.is_moderator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，需要版主权限"
        )
    return current_user

def create_user_tokens(user: User) -> dict:
    """为用户创建访问令牌和刷新令牌"""
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    token_data = {
        "sub": user.id,
        "tenant_id": user.tenant_id,
        "email": user.email,
        "role": user.role.value if user.role else "user"
    }
    
    access_token = create_access_token(
        data=token_data,
        expires_delta=access_token_expires
    )
    
    refresh_token = create_refresh_token(data=token_data)
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }

def verify_refresh_token(refresh_token: str, db: Session) -> Optional[User]:
    """验证刷新令牌并返回用户"""
    try:
        payload = verify_token(refresh_token)
        
        if payload is None:
            return None
        
        user_id: int = payload.get("sub")
        tenant_id: int = payload.get("tenant_id")
        
        if user_id is None or tenant_id is None:
            return None
        
        # 从数据库获取用户
        user = db.query(User).filter(
            User.id == user_id,
            User.tenant_id == tenant_id,
            User.is_active == True
        ).first()
        
        return user
        
    except JWTError:
        return None

def generate_password_reset_token(user_id: int, tenant_id: int) -> str:
    """生成密码重置令牌"""
    expire = datetime.utcnow() + timedelta(hours=1)  # 1小时有效期
    to_encode = {
        "sub": user_id,
        "tenant_id": tenant_id,
        "type": "password_reset",
        "exp": expire
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def verify_password_reset_token(token: str) -> Optional[dict]:
    """验证密码重置令牌"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        
        if payload.get("type") != "password_reset":
            return None
        
        return payload
        
    except JWTError:
        return None

def generate_email_verification_token(user_id: int, tenant_id: int, email: str) -> str:
    """生成邮箱验证令牌"""
    expire = datetime.utcnow() + timedelta(days=7)  # 7天有效期
    to_encode = {
        "sub": user_id,
        "tenant_id": tenant_id,
        "email": email,
        "type": "email_verification",
        "exp": expire
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def verify_email_verification_token(token: str) -> Optional[dict]:
    """验证邮箱验证令牌"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        
        if payload.get("type") != "email_verification":
            return None
        
        return payload
        
    except JWTError:
        return None

def check_user_permissions(user: User, required_permissions: list) -> bool:
    """检查用户权限"""
    user_permissions = []
    
    # 根据角色分配权限
    if user.role.value == "admin":
        user_permissions = ["all"]  # 管理员拥有所有权限
    elif user.role.value == "moderator":
        user_permissions = [
            "manage_rooms",
            "manage_messages",
            "manage_users",
            "view_reports"
        ]
    elif user.role.value == "user":
        user_permissions = [
            "send_messages",
            "create_rooms",
            "join_rooms",
            "upload_files"
        ]
    elif user.role.value == "guest":
        user_permissions = [
            "send_messages",
            "join_rooms"
        ]
    
    # 检查是否拥有所需权限
    if "all" in user_permissions:
        return True
    
    return all(perm in user_permissions for perm in required_permissions)

def require_permissions(required_permissions: list):
    """权限装饰器"""
    def permission_checker(current_user: User = Depends(get_current_active_user)):
        if not check_user_permissions(current_user, required_permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"权限不足，需要权限: {', '.join(required_permissions)}"
            )
        return current_user
    
    return permission_checker