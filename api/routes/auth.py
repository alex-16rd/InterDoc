from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import and_

from ..database import get_db
from ..models import User, Tenant
from ..utils.security import (
    hash_password, verify_password, create_access_token, 
    create_refresh_token, verify_token, get_current_user
)
from ..utils.validators import validate_email, validate_password, validate_display_name
from ..config import get_settings
from ..schemas.auth import (
    LoginRequest, RegisterRequest, AuthResponse, 
    RefreshTokenRequest, ChangePasswordRequest,
    ForgotPasswordRequest, ResetPasswordRequest
)

router = APIRouter(prefix="/auth", tags=["认证"])
security = HTTPBearer()
settings = get_settings()

@router.post("/register", response_model=AuthResponse, summary="用户注册")
async def register(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):
    """用户注册
    
    创建新用户账户，支持多租户模式。
    如果指定了租户ID，用户将加入该租户；
    否则将加入默认租户。
    """
    # 验证输入数据
    email_valid, email_error = validate_email(request.email)
    if not email_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=email_error
        )
    
    password_valid, password_error = validate_password(request.password)
    if not password_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=password_error
        )
    
    display_name_valid, display_name_error = validate_display_name(request.display_name)
    if not display_name_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=display_name_error
        )
    
    # 检查邮箱是否已存在
    existing_user = db.query(User).filter(User.email == request.email.lower()).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该邮箱已被注册"
        )
    
    # 获取租户
    tenant = None
    if request.tenant_id:
        tenant = db.query(Tenant).filter(
            and_(
                Tenant.id == request.tenant_id,
                Tenant.is_active == True
            )
        ).first()
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="指定的租户不存在或已禁用"
            )
    else:
        # 使用默认租户
        tenant = db.query(Tenant).filter(
            and_(
                Tenant.domain == "default",
                Tenant.is_active == True
            )
        ).first()
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="系统配置错误：找不到默认租户"
            )
    
    # 检查租户是否允许新用户注册
    if not tenant.can_create_user():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该租户已达到用户数量限制"
        )
    
    # 创建新用户
    hashed_password = hash_password(request.password)
    
    new_user = User(
        tenant_id=tenant.id,
        email=request.email.lower(),
        display_name=request.display_name.strip(),
        password_hash=hashed_password,
        role="user",  # 默认角色
        status="active",
        is_active=True,
        is_verified=False,  # 需要邮箱验证
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="创建用户失败"
        )
    
    # 生成访问令牌
    access_token = create_access_token(
        data={"sub": str(new_user.id), "tenant_id": str(tenant.id)}
    )
    refresh_token = create_refresh_token(
        data={"sub": str(new_user.id), "tenant_id": str(tenant.id)}
    )
    
    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=new_user.to_dict(),
        tenant=tenant.to_dict()
    )

@router.post("/login", response_model=AuthResponse, summary="用户登录")
async def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    """用户登录
    
    验证用户凭据并返回访问令牌。
    支持多租户模式，可以指定租户ID。
    """
    # 验证邮箱格式
    email_valid, email_error = validate_email(request.email)
    if not email_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=email_error
        )
    
    # 查找用户
    query = db.query(User).filter(User.email == request.email.lower())
    
    # 如果指定了租户ID，则限制在该租户内查找
    if request.tenant_id:
        tenant = db.query(Tenant).filter(
            and_(
                Tenant.id == request.tenant_id,
                Tenant.is_active == True
            )
        ).first()
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="指定的租户不存在或已禁用"
            )
        query = query.filter(User.tenant_id == request.tenant_id)
    
    user = query.first()
    
    # 验证用户存在性和密码
    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    # 检查用户状态
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户账户已被禁用"
        )
    
    if user.status == "suspended":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户账户已被暂停"
        )
    
    # 获取租户信息
    tenant = db.query(Tenant).filter(Tenant.id == user.tenant_id).first()
    if not tenant or not tenant.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户所属租户已被禁用"
        )
    
    # 更新最后登录时间
    user.update_last_login()
    user.update_last_active()
    
    try:
        db.commit()
    except Exception:
        db.rollback()
        # 登录时间更新失败不影响登录流程
        pass
    
    # 生成访问令牌
    access_token = create_access_token(
        data={"sub": str(user.id), "tenant_id": str(tenant.id)}
    )
    refresh_token = create_refresh_token(
        data={"sub": str(user.id), "tenant_id": str(tenant.id)}
    )
    
    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=user.to_dict(),
        tenant=tenant.to_dict()
    )

@router.post("/refresh", response_model=AuthResponse, summary="刷新访问令牌")
async def refresh_token(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    """刷新访问令牌
    
    使用刷新令牌获取新的访问令牌。
    """
    try:
        # 验证刷新令牌
        payload = verify_token(request.refresh_token, "refresh")
        user_id = payload.get("sub")
        tenant_id = payload.get("tenant_id")
        
        if not user_id or not tenant_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的刷新令牌"
            )
        
        # 查找用户
        user = db.query(User).filter(
            and_(
                User.id == int(user_id),
                User.tenant_id == int(tenant_id),
                User.is_active == True
            )
        ).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户不存在或已被禁用"
            )
        
        # 获取租户信息
        tenant = db.query(Tenant).filter(
            and_(
                Tenant.id == user.tenant_id,
                Tenant.is_active == True
            )
        ).first()
        
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="用户所属租户已被禁用"
            )
        
        # 更新最后活跃时间
        user.update_last_active()
        
        try:
            db.commit()
        except Exception:
            db.rollback()
            # 活跃时间更新失败不影响令牌刷新
            pass
        
        # 生成新的访问令牌
        access_token = create_access_token(
            data={"sub": str(user.id), "tenant_id": str(tenant.id)}
        )
        new_refresh_token = create_refresh_token(
            data={"sub": str(user.id), "tenant_id": str(tenant.id)}
        )
        
        return AuthResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=user.to_dict(),
            tenant=tenant.to_dict()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="刷新令牌无效或已过期"
        )

@router.post("/logout", summary="用户登出")
async def logout(
    current_user: User = Depends(get_current_user)
):
    """用户登出
    
    注销当前用户会话。
    注意：由于使用JWT，服务端无法直接撤销令牌，
    客户端需要删除本地存储的令牌。
    """
    return {"message": "登出成功"}

@router.post("/change-password", summary="修改密码")
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """修改密码
    
    用户修改自己的密码。
    """
    # 验证当前密码
    if not verify_password(request.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="当前密码错误"
        )
    
    # 验证新密码
    password_valid, password_error = validate_password(request.new_password)
    if not password_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=password_error
        )
    
    # 检查新密码是否与当前密码相同
    if verify_password(request.new_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="新密码不能与当前密码相同"
        )
    
    # 更新密码
    current_user.password_hash = hash_password(request.new_password)
    current_user.updated_at = datetime.utcnow()
    
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="密码修改失败"
        )
    
    return {"message": "密码修改成功"}

@router.get("/me", summary="获取当前用户信息")
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取当前用户信息
    
    返回当前登录用户的详细信息。
    """
    # 获取租户信息
    tenant = db.query(Tenant).filter(Tenant.id == current_user.tenant_id).first()
    
    return {
        "user": current_user.to_dict(),
        "tenant": tenant.to_dict() if tenant else None
    }

@router.post("/forgot-password", summary="忘记密码")
async def forgot_password(
    request: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    """忘记密码
    
    发送密码重置邮件。
    注意：这是一个占位实现，实际项目中需要集成邮件服务。
    """
    # 验证邮箱格式
    email_valid, email_error = validate_email(request.email)
    if not email_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=email_error
        )
    
    # 查找用户
    user = db.query(User).filter(
        and_(
            User.email == request.email.lower(),
            User.is_active == True
        )
    ).first()
    
    # 无论用户是否存在，都返回成功消息（安全考虑）
    if user:
        # TODO: 实现邮件发送逻辑
        # 1. 生成密码重置令牌
        # 2. 发送重置邮件
        # 3. 记录重置请求
        pass
    
    return {"message": "如果该邮箱已注册，您将收到密码重置邮件"}

@router.post("/reset-password", summary="重置密码")
async def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    """重置密码
    
    使用重置令牌重置密码。
    注意：这是一个占位实现，实际项目中需要验证重置令牌。
    """
    # TODO: 实现密码重置逻辑
    # 1. 验证重置令牌
    # 2. 查找对应用户
    # 3. 更新密码
    # 4. 使重置令牌失效
    
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="密码重置功能尚未实现"
    )