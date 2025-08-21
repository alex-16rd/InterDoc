from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from datetime import datetime, timedelta

from ..database import get_db
from ..models import Room, RoomMember, User, Message
from ..models.room import RoomType, MemberRole
from ..models.user import UserRole
from ..utils.security import get_current_user, require_admin, require_moderator
from ..utils.validators import validate_room_name, sanitize_input
from ..schemas.rooms import (
    RoomCreateRequest, RoomUpdateRequest, RoomSearchRequest,
    RoomJoinRequest, RoomMemberUpdateRequest, RoomResponse,
    RoomListResponse, RoomInfoResponse, RoomMemberResponse,
    RoomStatsResponse
)

router = APIRouter(prefix="/rooms", tags=["rooms"])

@router.get("/", response_model=RoomListResponse)
async def get_rooms(
    search: Optional[str] = Query(None, description="搜索关键词"),
    room_type: Optional[str] = Query(None, description="房间类型筛选"),
    is_active: Optional[bool] = Query(None, description="激活状态筛选"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取房间列表"""
    try:
        # 构建查询
        query = db.query(Room).filter(
            Room.tenant_id == current_user.tenant_id
        )
        
        # 搜索筛选
        if search:
            search_term = f"%{sanitize_input(search)}%"
            query = query.filter(
                or_(
                    Room.name.ilike(search_term),
                    Room.description.ilike(search_term)
                )
            )
        
        # 房间类型筛选
        if room_type:
            try:
                room_type_enum = RoomType(room_type)
                query = query.filter(Room.room_type == room_type_enum)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="无效的房间类型"
                )
        
        # 激活状态筛选
        if is_active is not None:
            query = query.filter(Room.is_active == is_active)
        
        # 权限筛选：普通用户只能看到公共房间和自己加入的房间
        if current_user.role == UserRole.USER:
            # 获取用户加入的房间ID
            joined_room_ids = db.query(RoomMember.room_id).filter(
                RoomMember.user_id == current_user.id
            ).subquery()
            
            query = query.filter(
                or_(
                    Room.room_type == RoomType.PUBLIC,
                    Room.id.in_(joined_room_ids)
                )
            )
        
        # 计算总数
        total = query.count()
        
        # 分页
        offset = (page - 1) * size
        rooms = query.order_by(desc(Room.created_at)).offset(offset).limit(size).all()
        
        # 转换为字典格式
        room_list = []
        for room in rooms:
            room_dict = room.to_dict()
            
            # 添加成员数量
            member_count = db.query(RoomMember).filter(
                RoomMember.room_id == room.id
            ).count()
            room_dict["member_count"] = member_count
            
            # 添加最新消息
            latest_message = db.query(Message).filter(
                Message.room_id == room.id
            ).order_by(desc(Message.created_at)).first()
            
            if latest_message:
                room_dict["latest_message"] = {
                    "content": latest_message.content[:100] + "..." if len(latest_message.content) > 100 else latest_message.content,
                    "sender_name": latest_message.sender.display_name,
                    "created_at": latest_message.created_at.isoformat()
                }
            else:
                room_dict["latest_message"] = None
            
            # 检查用户是否已加入
            is_member = db.query(RoomMember).filter(
                and_(
                    RoomMember.room_id == room.id,
                    RoomMember.user_id == current_user.id
                )
            ).first() is not None
            room_dict["is_member"] = is_member
            
            room_list.append(room_dict)
        
        # 计算总页数
        pages = (total + size - 1) // size
        
        return RoomListResponse(
            rooms=room_list,
            total=total,
            page=page,
            size=size,
            pages=pages
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取房间列表失败: {str(e)}"
        )

@router.post("/", response_model=RoomResponse)
async def create_room(
    room_data: RoomCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """创建房间"""
    try:
        # 验证房间名称
        if not validate_room_name(room_data.name):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="房间名称格式不正确"
            )
        
        # 检查房间名称是否已存在
        existing_room = db.query(Room).filter(
            and_(
                Room.tenant_id == current_user.tenant_id,
                Room.name == room_data.name
            )
        ).first()
        
        if existing_room:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="房间名称已存在"
            )
        
        # 检查租户是否可以创建更多房间
        tenant = current_user.tenant
        if not tenant.can_create_room():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="已达到房间数量限制"
            )
        
        # 创建房间
        room = Room(
            tenant_id=current_user.tenant_id,
            name=sanitize_input(room_data.name),
            description=sanitize_input(room_data.description) if room_data.description else None,
            room_type=RoomType(room_data.room_type),
            max_members=room_data.max_members,
            is_active=True,
            created_by=current_user.id
        )
        
        db.add(room)
        db.flush()  # 获取房间ID
        
        # 将创建者添加为房间所有者
        room_member = RoomMember(
            room_id=room.id,
            user_id=current_user.id,
            role=MemberRole.OWNER,
            can_send_messages=True,
            is_muted=False,
            joined_at=datetime.utcnow()
        )
        
        db.add(room_member)
        db.commit()
        
        return RoomResponse(
            success=True,
            message="房间创建成功",
            data=room.to_dict()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建房间失败: {str(e)}"
        )

@router.get("/{room_id}", response_model=RoomInfoResponse)
async def get_room(
    room_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取房间详细信息"""
    try:
        # 获取房间
        room = db.query(Room).filter(
            and_(
                Room.id == room_id,
                Room.tenant_id == current_user.tenant_id
            )
        ).first()
        
        if not room:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="房间不存在"
            )
        
        # 检查访问权限
        if not room.can_user_access(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此房间"
            )
        
        # 获取房间信息
        room_dict = room.to_dict()
        
        # 获取成员列表
        members = db.query(RoomMember).filter(
            RoomMember.room_id == room.id
        ).all()
        
        member_list = []
        for member in members:
            member_dict = {
                "user_id": member.user_id,
                "display_name": member.user.display_name,
                "avatar_url": member.user.avatar_url,
                "role": member.role.value,
                "can_send_messages": member.can_send_messages,
                "is_muted": member.is_muted,
                "joined_at": member.joined_at.isoformat()
            }
            member_list.append(member_dict)
        
        room_dict["members"] = member_list
        room_dict["member_count"] = len(member_list)
        
        # 获取用户在房间中的角色
        user_member = db.query(RoomMember).filter(
            and_(
                RoomMember.room_id == room.id,
                RoomMember.user_id == current_user.id
            )
        ).first()
        
        room_dict["user_role"] = user_member.role.value if user_member else None
        room_dict["can_send_messages"] = user_member.can_send_messages if user_member else False
        
        return RoomInfoResponse(
            success=True,
            message="获取房间信息成功",
            data=room_dict
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取房间信息失败: {str(e)}"
        )

@router.put("/{room_id}", response_model=RoomResponse)
async def update_room(
    room_id: int,
    room_data: RoomUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新房间信息"""
    try:
        # 获取房间
        room = db.query(Room).filter(
            and_(
                Room.id == room_id,
                Room.tenant_id == current_user.tenant_id
            )
        ).first()
        
        if not room:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="房间不存在"
            )
        
        # 检查权限：只有房间所有者、管理员或系统管理员可以更新
        user_member = db.query(RoomMember).filter(
            and_(
                RoomMember.room_id == room.id,
                RoomMember.user_id == current_user.id
            )
        ).first()
        
        if not (current_user.role in [UserRole.ADMIN, UserRole.MODERATOR] or 
                (user_member and user_member.role in [MemberRole.OWNER, MemberRole.ADMIN])):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权更新此房间"
            )
        
        # 更新房间信息
        if room_data.name is not None:
            if not validate_room_name(room_data.name):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="房间名称格式不正确"
                )
            
            # 检查名称是否已存在
            existing_room = db.query(Room).filter(
                and_(
                    Room.tenant_id == current_user.tenant_id,
                    Room.name == room_data.name,
                    Room.id != room_id
                )
            ).first()
            
            if existing_room:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="房间名称已存在"
                )
            
            room.name = sanitize_input(room_data.name)
        
        if room_data.description is not None:
            room.description = sanitize_input(room_data.description) if room_data.description else None
        
        if room_data.room_type is not None:
            room.room_type = RoomType(room_data.room_type)
        
        if room_data.max_members is not None:
            room.max_members = room_data.max_members
        
        if room_data.is_active is not None:
            room.is_active = room_data.is_active
        
        room.updated_at = datetime.utcnow()
        db.commit()
        
        return RoomResponse(
            success=True,
            message="房间更新成功",
            data=room.to_dict()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新房间失败: {str(e)}"
        )

@router.delete("/{room_id}", response_model=RoomResponse)
async def delete_room(
    room_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除房间"""
    try:
        # 获取房间
        room = db.query(Room).filter(
            and_(
                Room.id == room_id,
                Room.tenant_id == current_user.tenant_id
            )
        ).first()
        
        if not room:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="房间不存在"
            )
        
        # 检查权限：只有房间所有者或系统管理员可以删除
        user_member = db.query(RoomMember).filter(
            and_(
                RoomMember.room_id == room.id,
                RoomMember.user_id == current_user.id
            )
        ).first()
        
        if not (current_user.role == UserRole.ADMIN or 
                (user_member and user_member.role == MemberRole.OWNER)):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权删除此房间"
            )
        
        # 软删除房间
        room.is_active = False
        room.updated_at = datetime.utcnow()
        db.commit()
        
        return RoomResponse(
            success=True,
            message="房间删除成功",
            data={"id": room_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除房间失败: {str(e)}"
        )

@router.post("/{room_id}/join", response_model=RoomResponse)
async def join_room(
    room_id: int,
    join_data: RoomJoinRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """加入房间"""
    try:
        # 获取房间
        room = db.query(Room).filter(
            and_(
                Room.id == room_id,
                Room.tenant_id == current_user.tenant_id,
                Room.is_active == True
            )
        ).first()
        
        if not room:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="房间不存在或已禁用"
            )
        
        # 检查是否已经是成员
        existing_member = db.query(RoomMember).filter(
            and_(
                RoomMember.room_id == room.id,
                RoomMember.user_id == current_user.id
            )
        ).first()
        
        if existing_member:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="您已经是房间成员"
            )
        
        # 检查房间是否已满
        if room.is_full():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="房间已满"
            )
        
        # 检查私有房间的密码
        if room.room_type == RoomType.PRIVATE and room.password:
            if not join_data.password or not room.check_password(join_data.password):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="房间密码错误"
                )
        
        # 添加成员
        room_member = RoomMember(
            room_id=room.id,
            user_id=current_user.id,
            role=MemberRole.MEMBER,
            can_send_messages=True,
            is_muted=False,
            joined_at=datetime.utcnow()
        )
        
        db.add(room_member)
        db.commit()
        
        return RoomResponse(
            success=True,
            message="加入房间成功",
            data={"room_id": room_id, "user_id": current_user.id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"加入房间失败: {str(e)}"
        )

@router.post("/{room_id}/leave", response_model=RoomResponse)
async def leave_room(
    room_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """离开房间"""
    try:
        # 获取房间成员关系
        room_member = db.query(RoomMember).filter(
            and_(
                RoomMember.room_id == room_id,
                RoomMember.user_id == current_user.id
            )
        ).first()
        
        if not room_member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="您不是房间成员"
            )
        
        # 检查是否是房间所有者
        if room_member.role == MemberRole.OWNER:
            # 检查是否还有其他成员
            other_members = db.query(RoomMember).filter(
                and_(
                    RoomMember.room_id == room_id,
                    RoomMember.user_id != current_user.id
                )
            ).all()
            
            if other_members:
                # 将所有者权限转移给第一个管理员，如果没有管理员则转移给第一个成员
                new_owner = None
                for member in other_members:
                    if member.role == MemberRole.ADMIN:
                        new_owner = member
                        break
                
                if not new_owner:
                    new_owner = other_members[0]
                
                new_owner.role = MemberRole.OWNER
                db.add(new_owner)
        
        # 删除成员关系
        db.delete(room_member)
        db.commit()
        
        return RoomResponse(
            success=True,
            message="离开房间成功",
            data={"room_id": room_id, "user_id": current_user.id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"离开房间失败: {str(e)}"
        )

@router.get("/{room_id}/members", response_model=RoomMemberResponse)
async def get_room_members(
    room_id: int,
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(50, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取房间成员列表"""
    try:
        # 检查房间是否存在和访问权限
        room = db.query(Room).filter(
            and_(
                Room.id == room_id,
                Room.tenant_id == current_user.tenant_id
            )
        ).first()
        
        if not room:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="房间不存在"
            )
        
        if not room.can_user_access(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此房间"
            )
        
        # 获取成员列表
        query = db.query(RoomMember).filter(
            RoomMember.room_id == room_id
        )
        
        total = query.count()
        offset = (page - 1) * size
        members = query.offset(offset).limit(size).all()
        
        member_list = []
        for member in members:
            member_dict = {
                "user_id": member.user_id,
                "display_name": member.user.display_name,
                "avatar_url": member.user.avatar_url,
                "role": member.role.value,
                "can_send_messages": member.can_send_messages,
                "is_muted": member.is_muted,
                "joined_at": member.joined_at.isoformat(),
                "last_active_at": member.user.last_active_at.isoformat() if member.user.last_active_at else None
            }
            member_list.append(member_dict)
        
        pages = (total + size - 1) // size
        
        return RoomMemberResponse(
            members=member_list,
            total=total,
            page=page,
            size=size,
            pages=pages
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取房间成员失败: {str(e)}"
        )

@router.put("/{room_id}/members/{user_id}", response_model=RoomResponse)
async def update_room_member(
    room_id: int,
    user_id: int,
    member_data: RoomMemberUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新房间成员信息"""
    try:
        # 获取房间成员关系
        room_member = db.query(RoomMember).filter(
            and_(
                RoomMember.room_id == room_id,
                RoomMember.user_id == user_id
            )
        ).first()
        
        if not room_member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="房间成员不存在"
            )
        
        # 检查权限
        current_member = db.query(RoomMember).filter(
            and_(
                RoomMember.room_id == room_id,
                RoomMember.user_id == current_user.id
            )
        ).first()
        
        if not (current_user.role in [UserRole.ADMIN, UserRole.MODERATOR] or 
                (current_member and current_member.role in [MemberRole.OWNER, MemberRole.ADMIN])):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权管理房间成员"
            )
        
        # 不能修改所有者的权限（除非是系统管理员）
        if (room_member.role == MemberRole.OWNER and 
            current_user.role != UserRole.ADMIN):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权修改房间所有者"
            )
        
        # 更新成员信息
        if member_data.role is not None:
            room_member.role = MemberRole(member_data.role)
        
        if member_data.can_send_messages is not None:
            room_member.can_send_messages = member_data.can_send_messages
        
        if member_data.is_muted is not None:
            room_member.is_muted = member_data.is_muted
        
        db.commit()
        
        return RoomResponse(
            success=True,
            message="房间成员更新成功",
            data={
                "room_id": room_id,
                "user_id": user_id,
                "role": room_member.role.value,
                "can_send_messages": room_member.can_send_messages,
                "is_muted": room_member.is_muted
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新房间成员失败: {str(e)}"
        )

@router.delete("/{room_id}/members/{user_id}", response_model=RoomResponse)
async def remove_room_member(
    room_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """移除房间成员"""
    try:
        # 获取房间成员关系
        room_member = db.query(RoomMember).filter(
            and_(
                RoomMember.room_id == room_id,
                RoomMember.user_id == user_id
            )
        ).first()
        
        if not room_member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="房间成员不存在"
            )
        
        # 检查权限
        current_member = db.query(RoomMember).filter(
            and_(
                RoomMember.room_id == room_id,
                RoomMember.user_id == current_user.id
            )
        ).first()
        
        if not (current_user.role in [UserRole.ADMIN, UserRole.MODERATOR] or 
                (current_member and current_member.role in [MemberRole.OWNER, MemberRole.ADMIN]) or
                current_user.id == user_id):  # 用户可以移除自己
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权移除房间成员"
            )
        
        # 不能移除房间所有者（除非是系统管理员）
        if (room_member.role == MemberRole.OWNER and 
            current_user.role != UserRole.ADMIN):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权移除房间所有者"
            )
        
        # 删除成员关系
        db.delete(room_member)
        db.commit()
        
        return RoomResponse(
            success=True,
            message="房间成员移除成功",
            data={"room_id": room_id, "user_id": user_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"移除房间成员失败: {str(e)}"
        )

@router.get("/stats", response_model=RoomStatsResponse)
async def get_room_stats(
    current_user: User = Depends(require_moderator),
    db: Session = Depends(get_db)
):
    """获取房间统计信息"""
    try:
        # 总房间数
        total_rooms = db.query(Room).filter(
            Room.tenant_id == current_user.tenant_id
        ).count()
        
        # 活跃房间数
        active_rooms = db.query(Room).filter(
            and_(
                Room.tenant_id == current_user.tenant_id,
                Room.is_active == True
            )
        ).count()
        
        # 今日新增房间数
        today = datetime.utcnow().date()
        new_rooms_today = db.query(Room).filter(
            and_(
                Room.tenant_id == current_user.tenant_id,
                func.date(Room.created_at) == today
            )
        ).count()
        
        # 房间类型分布
        type_distribution = {}
        for room_type in RoomType:
            count = db.query(Room).filter(
                and_(
                    Room.tenant_id == current_user.tenant_id,
                    Room.room_type == room_type
                )
            ).count()
            type_distribution[room_type.value] = count
        
        # 平均成员数
        avg_members = db.query(func.avg(func.count(RoomMember.id))).select_from(
            Room
        ).join(RoomMember).filter(
            Room.tenant_id == current_user.tenant_id
        ).group_by(Room.id).scalar() or 0
        
        return RoomStatsResponse(
            total_rooms=total_rooms,
            active_rooms=active_rooms,
            new_rooms_today=new_rooms_today,
            type_distribution=type_distribution,
            avg_members=round(float(avg_members), 2)
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取房间统计失败: {str(e)}"
        )