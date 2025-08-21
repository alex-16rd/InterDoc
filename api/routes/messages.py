from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from datetime import datetime, timedelta

from ..database import get_db
from ..models import Message, MessageRead, Room, RoomMember, User
from ..models.message import MessageType, MessageStatus
from ..models.room import MemberRole
from ..models.user import UserRole
from ..utils.security import get_current_user, require_admin, require_moderator
from ..utils.validators import validate_message_content, sanitize_input
from ..schemas.messages import (
    MessageCreateRequest, MessageUpdateRequest, MessageSearchRequest,
    MessageResponse, MessageListResponse, MessageStatsResponse
)

router = APIRouter(prefix="/messages", tags=["messages"])

@router.get("/room/{room_id}", response_model=MessageListResponse)
async def get_room_messages(
    room_id: int,
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(50, ge=1, le=100, description="每页数量"),
    message_type: Optional[str] = Query(None, description="消息类型筛选"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取房间消息列表"""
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
        
        # 检查用户是否有权限访问房间
        if not room.can_user_access(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此房间"
            )
        
        # 构建查询
        query = db.query(Message).filter(
            and_(
                Message.room_id == room_id,
                Message.status != MessageStatus.DELETED
            )
        )
        
        # 消息类型筛选
        if message_type:
            try:
                msg_type = MessageType(message_type)
                query = query.filter(Message.message_type == msg_type)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="无效的消息类型"
                )
        
        # 搜索筛选
        if search:
            search_term = f"%{sanitize_input(search)}%"
            query = query.filter(Message.content.ilike(search_term))
        
        # 计算总数
        total = query.count()
        
        # 分页
        offset = (page - 1) * size
        messages = query.order_by(desc(Message.created_at)).offset(offset).limit(size).all()
        
        # 转换为字典格式
        message_list = []
        for message in messages:
            message_dict = message.to_dict()
            
            # 添加发送者信息
            message_dict["sender"] = {
                "id": message.sender.id,
                "display_name": message.sender.display_name,
                "avatar_url": message.sender.avatar_url
            }
            
            # 添加回复信息
            if message.parent_id:
                parent_message = db.query(Message).filter(
                    Message.id == message.parent_id
                ).first()
                if parent_message:
                    message_dict["parent_message"] = {
                        "id": parent_message.id,
                        "content": parent_message.content[:100] + "..." if len(parent_message.content) > 100 else parent_message.content,
                        "sender_name": parent_message.sender.display_name
                    }
            
            # 检查用户是否已读
            is_read = db.query(MessageRead).filter(
                and_(
                    MessageRead.message_id == message.id,
                    MessageRead.user_id == current_user.id
                )
            ).first() is not None
            message_dict["is_read"] = is_read
            
            message_list.append(message_dict)
        
        # 计算总页数
        pages = (total + size - 1) // size
        
        # 标记消息为已读
        unread_messages = [msg for msg in messages if not db.query(MessageRead).filter(
            and_(
                MessageRead.message_id == msg.id,
                MessageRead.user_id == current_user.id
            )
        ).first()]
        
        for message in unread_messages:
            message_read = MessageRead(
                message_id=message.id,
                user_id=current_user.id,
                read_at=datetime.utcnow()
            )
            db.add(message_read)
        
        db.commit()
        
        return MessageListResponse(
            messages=message_list,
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
            detail=f"获取消息列表失败: {str(e)}"
        )

@router.post("/room/{room_id}", response_model=MessageResponse)
async def send_message(
    room_id: int,
    message_data: MessageCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """发送消息"""
    try:
        # 检查房间是否存在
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
        
        # 检查用户是否可以发送消息
        if not room.can_user_send_message(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权在此房间发送消息"
            )
        
        # 验证消息内容
        if not validate_message_content(message_data.content):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="消息内容格式不正确"
            )
        
        # 检查父消息是否存在（如果是回复）
        parent_message = None
        if message_data.parent_id:
            parent_message = db.query(Message).filter(
                and_(
                    Message.id == message_data.parent_id,
                    Message.room_id == room_id,
                    Message.status != MessageStatus.DELETED
                )
            ).first()
            
            if not parent_message:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="回复的消息不存在"
                )
        
        # 创建消息
        message = Message(
            room_id=room_id,
            sender_id=current_user.id,
            content=sanitize_input(message_data.content),
            message_type=MessageType(message_data.message_type),
            parent_id=message_data.parent_id,
            attachments=message_data.attachments,
            mentions=message_data.mentions,
            status=MessageStatus.SENT,
            created_at=datetime.utcnow()
        )
        
        db.add(message)
        db.flush()  # 获取消息ID
        
        # 自动标记发送者已读
        message_read = MessageRead(
            message_id=message.id,
            user_id=current_user.id,
            read_at=datetime.utcnow()
        )
        db.add(message_read)
        
        db.commit()
        
        # 返回消息信息
        message_dict = message.to_dict()
        message_dict["sender"] = {
            "id": current_user.id,
            "display_name": current_user.display_name,
            "avatar_url": current_user.avatar_url
        }
        
        return MessageResponse(
            success=True,
            message="消息发送成功",
            data=message_dict
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"发送消息失败: {str(e)}"
        )

@router.get("/{message_id}", response_model=MessageResponse)
async def get_message(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取单条消息详情"""
    try:
        # 获取消息
        message = db.query(Message).filter(
            Message.id == message_id
        ).first()
        
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="消息不存在"
            )
        
        # 检查访问权限
        room = message.room
        if room.tenant_id != current_user.tenant_id or not room.can_user_access(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此消息"
            )
        
        # 检查消息状态
        if message.status == MessageStatus.DELETED:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="消息已被删除"
            )
        
        # 转换为字典格式
        message_dict = message.to_dict()
        message_dict["sender"] = {
            "id": message.sender.id,
            "display_name": message.sender.display_name,
            "avatar_url": message.sender.avatar_url
        }
        
        # 添加回复信息
        if message.parent_id:
            parent_message = db.query(Message).filter(
                Message.id == message.parent_id
            ).first()
            if parent_message:
                message_dict["parent_message"] = {
                    "id": parent_message.id,
                    "content": parent_message.content,
                    "sender_name": parent_message.sender.display_name
                }
        
        # 获取回复列表
        replies = db.query(Message).filter(
            and_(
                Message.parent_id == message_id,
                Message.status != MessageStatus.DELETED
            )
        ).order_by(Message.created_at).all()
        
        reply_list = []
        for reply in replies:
            reply_dict = reply.to_dict()
            reply_dict["sender"] = {
                "id": reply.sender.id,
                "display_name": reply.sender.display_name,
                "avatar_url": reply.sender.avatar_url
            }
            reply_list.append(reply_dict)
        
        message_dict["replies"] = reply_list
        
        # 标记为已读
        existing_read = db.query(MessageRead).filter(
            and_(
                MessageRead.message_id == message_id,
                MessageRead.user_id == current_user.id
            )
        ).first()
        
        if not existing_read:
            message_read = MessageRead(
                message_id=message_id,
                user_id=current_user.id,
                read_at=datetime.utcnow()
            )
            db.add(message_read)
            db.commit()
        
        return MessageResponse(
            success=True,
            message="获取消息成功",
            data=message_dict
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取消息失败: {str(e)}"
        )

@router.put("/{message_id}", response_model=MessageResponse)
async def update_message(
    message_id: int,
    message_data: MessageUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新消息"""
    try:
        # 获取消息
        message = db.query(Message).filter(
            Message.id == message_id
        ).first()
        
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="消息不存在"
            )
        
        # 检查权限：只有消息发送者或管理员可以编辑
        if not message.can_user_edit(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权编辑此消息"
            )
        
        # 检查消息状态
        if message.status == MessageStatus.DELETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无法编辑已删除的消息"
            )
        
        # 验证新内容
        if message_data.content and not validate_message_content(message_data.content):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="消息内容格式不正确"
            )
        
        # 更新消息
        if message_data.content is not None:
            message.content = sanitize_input(message_data.content)
            message.is_edited = True
            message.edited_at = datetime.utcnow()
        
        if message_data.attachments is not None:
            message.attachments = message_data.attachments
        
        message.updated_at = datetime.utcnow()
        db.commit()
        
        # 返回更新后的消息
        message_dict = message.to_dict()
        message_dict["sender"] = {
            "id": message.sender.id,
            "display_name": message.sender.display_name,
            "avatar_url": message.sender.avatar_url
        }
        
        return MessageResponse(
            success=True,
            message="消息更新成功",
            data=message_dict
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新消息失败: {str(e)}"
        )

@router.delete("/{message_id}", response_model=MessageResponse)
async def delete_message(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除消息"""
    try:
        # 获取消息
        message = db.query(Message).filter(
            Message.id == message_id
        ).first()
        
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="消息不存在"
            )
        
        # 检查权限：只有消息发送者或管理员可以删除
        if not message.can_user_delete(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权删除此消息"
            )
        
        # 软删除消息
        message.status = MessageStatus.DELETED
        message.deleted_at = datetime.utcnow()
        message.updated_at = datetime.utcnow()
        db.commit()
        
        return MessageResponse(
            success=True,
            message="消息删除成功",
            data={"id": message_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除消息失败: {str(e)}"
        )

@router.post("/{message_id}/reaction", response_model=MessageResponse)
async def add_reaction(
    message_id: int,
    emoji: str = Query(..., description="表情符号"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """添加表情反应"""
    try:
        # 获取消息
        message = db.query(Message).filter(
            Message.id == message_id
        ).first()
        
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="消息不存在"
            )
        
        # 检查访问权限
        room = message.room
        if room.tenant_id != current_user.tenant_id or not room.can_user_access(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此消息"
            )
        
        # 添加表情反应
        message.add_reaction(current_user.id, emoji)
        db.commit()
        
        return MessageResponse(
            success=True,
            message="表情反应添加成功",
            data={"message_id": message_id, "emoji": emoji}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"添加表情反应失败: {str(e)}"
        )

@router.delete("/{message_id}/reaction", response_model=MessageResponse)
async def remove_reaction(
    message_id: int,
    emoji: str = Query(..., description="表情符号"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """移除表情反应"""
    try:
        # 获取消息
        message = db.query(Message).filter(
            Message.id == message_id
        ).first()
        
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="消息不存在"
            )
        
        # 检查访问权限
        room = message.room
        if room.tenant_id != current_user.tenant_id or not room.can_user_access(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此消息"
            )
        
        # 移除表情反应
        message.remove_reaction(current_user.id, emoji)
        db.commit()
        
        return MessageResponse(
            success=True,
            message="表情反应移除成功",
            data={"message_id": message_id, "emoji": emoji}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"移除表情反应失败: {str(e)}"
        )

@router.post("/{message_id}/pin", response_model=MessageResponse)
async def pin_message(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """置顶消息"""
    try:
        # 获取消息
        message = db.query(Message).filter(
            Message.id == message_id
        ).first()
        
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="消息不存在"
            )
        
        # 检查权限：只有房间管理员或系统管理员可以置顶
        if not message.can_user_pin(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权置顶此消息"
            )
        
        # 置顶消息
        message.is_pinned = True
        message.pinned_at = datetime.utcnow()
        message.pinned_by = current_user.id
        message.updated_at = datetime.utcnow()
        db.commit()
        
        return MessageResponse(
            success=True,
            message="消息置顶成功",
            data={"message_id": message_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"置顶消息失败: {str(e)}"
        )

@router.delete("/{message_id}/pin", response_model=MessageResponse)
async def unpin_message(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """取消置顶消息"""
    try:
        # 获取消息
        message = db.query(Message).filter(
            Message.id == message_id
        ).first()
        
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="消息不存在"
            )
        
        # 检查权限
        if not message.can_user_pin(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权取消置顶此消息"
            )
        
        # 取消置顶
        message.is_pinned = False
        message.pinned_at = None
        message.pinned_by = None
        message.updated_at = datetime.utcnow()
        db.commit()
        
        return MessageResponse(
            success=True,
            message="取消置顶成功",
            data={"message_id": message_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"取消置顶失败: {str(e)}"
        )

@router.post("/upload", response_model=MessageResponse)
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """上传文件"""
    try:
        # 检查文件大小（10MB限制）
        max_size = 10 * 1024 * 1024  # 10MB
        if file.size and file.size > max_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="文件大小超过限制（10MB）"
            )
        
        # 检查文件类型
        allowed_types = {
            'image/jpeg', 'image/png', 'image/gif', 'image/webp',
            'application/pdf', 'text/plain', 'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'audio/mpeg', 'audio/wav', 'video/mp4', 'video/webm'
        }
        
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不支持的文件类型"
            )
        
        # 读取文件内容
        content = await file.read()
        
        # 这里应该将文件上传到云存储服务（如AWS S3、阿里云OSS等）
        # 为了演示，我们只返回一个模拟的URL
        file_url = f"https://example.com/uploads/{file.filename}"
        
        # 构建文件信息
        file_info = {
            "url": file_url,
            "filename": file.filename,
            "content_type": file.content_type,
            "size": len(content)
        }
        
        return MessageResponse(
            success=True,
            message="文件上传成功",
            data=file_info
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文件上传失败: {str(e)}"
        )

@router.get("/stats", response_model=MessageStatsResponse)
async def get_message_stats(
    current_user: User = Depends(require_moderator),
    db: Session = Depends(get_db)
):
    """获取消息统计信息"""
    try:
        # 总消息数
        total_messages = db.query(Message).join(Room).filter(
            Room.tenant_id == current_user.tenant_id
        ).count()
        
        # 今日消息数
        today = datetime.utcnow().date()
        messages_today = db.query(Message).join(Room).filter(
            and_(
                Room.tenant_id == current_user.tenant_id,
                func.date(Message.created_at) == today
            )
        ).count()
        
        # 消息类型分布
        type_distribution = {}
        for msg_type in MessageType:
            count = db.query(Message).join(Room).filter(
                and_(
                    Room.tenant_id == current_user.tenant_id,
                    Message.message_type == msg_type
                )
            ).count()
            type_distribution[msg_type.value] = count
        
        # 活跃用户数（今日发送过消息的用户）
        active_users_today = db.query(func.count(func.distinct(Message.sender_id))).join(Room).filter(
            and_(
                Room.tenant_id == current_user.tenant_id,
                func.date(Message.created_at) == today
            )
        ).scalar() or 0
        
        # 平均每日消息数（最近7天）
        week_ago = datetime.utcnow() - timedelta(days=7)
        messages_last_week = db.query(Message).join(Room).filter(
            and_(
                Room.tenant_id == current_user.tenant_id,
                Message.created_at >= week_ago
            )
        ).count()
        avg_messages_per_day = round(messages_last_week / 7, 2)
        
        return MessageStatsResponse(
            total_messages=total_messages,
            messages_today=messages_today,
            active_users_today=active_users_today,
            type_distribution=type_distribution,
            avg_messages_per_day=avg_messages_per_day
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取消息统计失败: {str(e)}"
        )