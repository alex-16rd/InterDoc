from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

from ..database import get_db
from ..models import User, Tenant
from ..utils.security import get_current_user, require_admin, require_moderator
from ..utils.validators import validate_display_name, validate_email
from ..schemas.users import (
    UserResponse, UserListResponse, UserCreateRequest, 
    UserUpdateRequest, UserSearchRequest, UserInviteRequest
)
from ..schemas.auth import APIResponse

router = APIRouter(prefix="/users", tags=["用户管理"])

@router.get("/", response_model=UserListResponse, summary="获取用户列表")
async def get_users(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    role: Optional[str] = Query(None, description="角色筛选"),
    status: Optional[str] = Query(None, description="状态筛选"),
    is_active: Optional[bool] = Query(None, description="激活状态筛选"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户列表
    
    支持分页、搜索和筛选功能。
    普通用户只能查看同租户的基本用户信息，
    管理员和版主可以查看详细信息。
    """
    # 构建查询
    query = db.query(User).filter(User.tenant_id == current_user.tenant_id)
    
    # 搜索功能
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                User.display_name.ilike(search_term),
                User.email.ilike(search_term)
            )
        )
    
    # 角色筛选
    if role:
        query = query.filter(User.role == role)
    
    # 状态筛选
    if status:
        query = query.filter(User.status == status)
    
    # 激活状态筛选
    if is_active is not None:
        query = query.filter(User.is_active == is_active)
    
    # 获取总数
    total = query.count()
    
    # 分页
    offset = (page - 1) * size
    users = query.offset(offset).limit(size).all()
    
    # 根据用户权限决定返回的信息详细程度
    include_sensitive = current_user.is_admin() or current_user.is_moderator()
    
    user_list = []
    for user in users:
        user_dict = user.to_dict()
        if not include_sensitive:
            # 普通用户只能看到基本信息
            user_dict = {
                "id": user_dict["id"],
                "display_name": user_dict["display_name"],
                "avatar_url": user_dict.get("avatar_url"),
                "role": user_dict["role"],
                "status": user_dict["status"],
                "is_active": user_dict["is_active"],
                "created_at": user_dict["created_at"]
            }
        user_list.append(user_dict)
    
    return UserListResponse(
        users=user_list,
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size
    )

@router.get("/me", response_model=UserResponse, summary="获取当前用户信息")
async def get_current_user_profile(
    current_user: User = Depends(get_current_user)
):
    """获取当前用户的详细信息"""
    return UserResponse(
        success=True,
        message="获取用户信息成功",
        data=current_user.to_dict()
    )

@router.get("/{user_id}", response_model=UserResponse, summary="获取指定用户信息")
async def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取指定用户的信息
    
    普通用户只能查看同租户用户的基本信息，
    管理员和版主可以查看详细信息。
    """
    # 查找用户
    user = db.query(User).filter(
        and_(
            User.id == user_id,
            User.tenant_id == current_user.tenant_id
        )
    ).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 根据权限返回不同详细程度的信息
    include_sensitive = (
        current_user.id == user.id or 
        current_user.is_admin() or 
        current_user.is_moderator()
    )
    
    user_dict = user.to_dict()
    if not include_sensitive:
        # 普通用户只能看到基本信息
        user_dict = {
            "id": user_dict["id"],
            "display_name": user_dict["display_name"],
            "avatar_url": user_dict.get("avatar_url"),
            "bio": user_dict.get("bio"),
            "role": user_dict["role"],
            "status": user_dict["status"],
            "is_active": user_dict["is_active"],
            "created_at": user_dict["created_at"]
        }
    
    return UserResponse(
        success=True,
        message="获取用户信息成功",
        data=user_dict
    )

@router.put("/me", response_model=UserResponse, summary="更新当前用户信息")
async def update_current_user(
    request: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新当前用户的信息"""
    # 验证显示名称
    if request.display_name:
        display_name_valid, display_name_error = validate_display_name(request.display_name)
        if not display_name_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=display_name_error
            )
        current_user.display_name = request.display_name.strip()
    
    # 更新其他字段
    if request.avatar_url is not None:
        current_user.avatar_url = request.avatar_url
    
    if request.bio is not None:
        current_user.bio = request.bio[:500] if request.bio else None  # 限制长度
    
    current_user.updated_at = func.now()
    
    try:
        db.commit()
        db.refresh(current_user)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新用户信息失败"
        )
    
    return UserResponse(
        success=True,
        message="用户信息更新成功",
        data=current_user.to_dict()
    )

@router.put("/{user_id}", response_model=UserResponse, summary="更新指定用户信息")
async def update_user(
    user_id: int,
    request: UserUpdateRequest,
    current_user: User = Depends(require_moderator),
    db: Session = Depends(get_db)
):
    """更新指定用户的信息
    
    需要版主或管理员权限。
    """
    # 查找用户
    user = db.query(User).filter(
        and_(
            User.id == user_id,
            User.tenant_id == current_user.tenant_id
        )
    ).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 检查权限：只有管理员可以修改其他管理员
    if user.is_admin() and not current_user.is_admin():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足：无法修改管理员用户"
        )
    
    # 更新字段
    if request.display_name:
        display_name_valid, display_name_error = validate_display_name(request.display_name)
        if not display_name_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=display_name_error
            )
        user.display_name = request.display_name.strip()
    
    if request.avatar_url is not None:
        user.avatar_url = request.avatar_url
    
    if request.bio is not None:
        user.bio = request.bio[:500] if request.bio else None
    
    # 管理员可以修改角色和状态
    if current_user.is_admin():
        if request.role:
            if request.role in ["user", "moderator", "admin"]:
                user.role = request.role
        
        if request.status:
            if request.status in ["active", "inactive", "suspended"]:
                user.status = request.status
        
        if request.is_active is not None:
            user.is_active = request.is_active
    
    user.updated_at = func.now()
    
    try:
        db.commit()
        db.refresh(user)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新用户信息失败"
        )
    
    return UserResponse(
        success=True,
        message="用户信息更新成功",
        data=user.to_dict()
    )

@router.post("/invite", response_model=APIResponse, summary="邀请新用户")
async def invite_user(
    request: UserInviteRequest,
    current_user: User = Depends(require_moderator),
    db: Session = Depends(get_db)
):
    """邀请新用户加入租户
    
    需要版主或管理员权限。
    注意：这是一个占位实现，实际项目中需要发送邀请邮件。
    """
    # 验证邮箱
    email_valid, email_error = validate_email(request.email)
    if not email_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=email_error
        )
    
    # 检查邮箱是否已存在
    existing_user = db.query(User).filter(User.email == request.email.lower()).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该邮箱已被注册"
        )
    
    # 检查租户是否可以创建新用户
    tenant = db.query(Tenant).filter(Tenant.id == current_user.tenant_id).first()
    if not tenant.can_create_user():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="租户已达到用户数量限制"
        )
    
    # TODO: 实现邀请逻辑
    # 1. 生成邀请令牌
    # 2. 发送邀请邮件
    # 3. 记录邀请信息
    
    return APIResponse(
        success=True,
        message=f"邀请邮件已发送至 {request.email}",
        data={"email": request.email, "role": request.role}
    )

@router.delete("/{user_id}", response_model=APIResponse, summary="删除用户")
async def delete_user(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """删除用户
    
    需要管理员权限。
    注意：这会软删除用户（设置为非激活状态）。
    """
    # 查找用户
    user = db.query(User).filter(
        and_(
            User.id == user_id,
            User.tenant_id == current_user.tenant_id
        )
    ).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 不能删除自己
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能删除自己的账户"
        )
    
    # 软删除：设置为非激活状态
    user.is_active = False
    user.status = "inactive"
    user.updated_at = func.now()
    
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除用户失败"
        )
    
    return APIResponse(
        success=True,
        message="用户已被删除",
        data={"user_id": user_id}
    )

@router.post("/{user_id}/activate", response_model=APIResponse, summary="激活用户")
async def activate_user(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """激活用户
    
    需要管理员权限。
    """
    # 查找用户
    user = db.query(User).filter(
        and_(
            User.id == user_id,
            User.tenant_id == current_user.tenant_id
        )
    ).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 激活用户
    user.is_active = True
    user.status = "active"
    user.updated_at = func.now()
    
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="激活用户失败"
        )
    
    return APIResponse(
        success=True,
        message="用户已被激活",
        data={"user_id": user_id}
    )

@router.post("/{user_id}/suspend", response_model=APIResponse, summary="暂停用户")
async def suspend_user(
    user_id: int,
    current_user: User = Depends(require_moderator),
    db: Session = Depends(get_db)
):
    """暂停用户
    
    需要版主或管理员权限。
    """
    # 查找用户
    user = db.query(User).filter(
        and_(
            User.id == user_id,
            User.tenant_id == current_user.tenant_id
        )
    ).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 检查权限：只有管理员可以暂停其他管理员
    if user.is_admin() and not current_user.is_admin():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足：无法暂停管理员用户"
        )
    
    # 不能暂停自己
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能暂停自己的账户"
        )
    
    # 暂停用户
    user.status = "suspended"
    user.updated_at = func.now()
    
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="暂停用户失败"
        )
    
    return APIResponse(
        success=True,
        message="用户已被暂停",
        data={"user_id": user_id}
    )