from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
import logging

from ..database import get_db
from ..websocket import websocket_endpoint, get_connection_manager
from ..models import User
from ..utils.security import get_current_user

# 配置日志
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ws", tags=["WebSocket"])

@router.websocket("/chat")
async def websocket_chat_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT 访问令牌"),
    db: Session = Depends(get_db)
):
    """WebSocket 聊天端点
    
    连接参数:
    - token: JWT 访问令牌
    
    支持的消息类型:
    - join_room: 加入房间 {"type": "join_room", "room_id": 1}
    - leave_room: 离开房间 {"type": "leave_room", "room_id": 1}
    - send_message: 发送消息 {"type": "send_message", "room_id": 1, "content": "Hello", "message_type": "text"}
    - typing: 打字指示器 {"type": "typing", "room_id": 1, "is_typing": true}
    - ping: 心跳检测 {"type": "ping"}
    
    响应消息类型:
    - connection_established: 连接建立成功
    - join_room_response: 加入房间响应
    - leave_room_response: 离开房间响应
    - send_message_response: 发送消息响应
    - new_message: 新消息通知
    - user_joined: 用户加入房间通知
    - user_left: 用户离开房间通知
    - typing_indicator: 打字指示器
    - pong: 心跳响应
    - error: 错误消息
    """
    await websocket_endpoint(websocket, token, db)

@router.get("/stats")
async def get_websocket_stats(
    current_user: User = Depends(get_current_user)
):
    """获取 WebSocket 连接统计信息
    
    需要管理员权限
    """
    # 检查权限
    if not current_user.is_admin():
        raise HTTPException(
            status_code=403,
            detail="需要管理员权限"
        )
    
    manager = get_connection_manager()
    
    return {
        "online_users_count": manager.get_online_users_count(),
        "active_rooms_count": len(manager.room_subscriptions),
        "total_connections": len(manager.active_connections),
        "room_subscriptions": {
            str(room_id): len(users) 
            for room_id, users in manager.room_subscriptions.items()
        }
    }

@router.get("/room/{room_id}/online-users")
async def get_room_online_users(
    room_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取房间内在线用户列表"""
    from ..models import Room, RoomMember
    from sqlalchemy import and_
    
    # 检查用户是否有权限访问房间
    room = db.query(Room).filter(
        and_(
            Room.id == room_id,
            Room.tenant_id == current_user.tenant_id
        )
    ).first()
    
    if not room:
        raise HTTPException(status_code=404, detail="房间不存在")
    
    # 检查用户是否是房间成员
    membership = db.query(RoomMember).filter(
        and_(
            RoomMember.room_id == room_id,
            RoomMember.user_id == current_user.id
        )
    ).first()
    
    if not membership and not current_user.is_admin():
        raise HTTPException(status_code=403, detail="无权访问此房间")
    
    manager = get_connection_manager()
    online_user_ids = manager.get_room_online_users(room_id)
    
    # 获取在线用户详细信息
    online_users = db.query(User).filter(
        User.id.in_(online_user_ids)
    ).all()
    
    return {
        "room_id": room_id,
        "online_users_count": len(online_users),
        "online_users": [
            {
                "id": user.id,
                "display_name": user.display_name,
                "avatar_url": user.avatar_url,
                "status": user.status.value
            }
            for user in online_users
        ]
    }

@router.post("/broadcast/{room_id}")
async def broadcast_to_room(
    room_id: int,
    message: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """向房间广播系统消息
    
    需要管理员权限
    """
    from ..models import Room
    from sqlalchemy import and_
    
    # 检查权限
    if not current_user.is_admin():
        raise HTTPException(
            status_code=403,
            detail="需要管理员权限"
        )
    
    # 检查房间是否存在
    room = db.query(Room).filter(
        and_(
            Room.id == room_id,
            Room.tenant_id == current_user.tenant_id
        )
    ).first()
    
    if not room:
        raise HTTPException(status_code=404, detail="房间不存在")
    
    manager = get_connection_manager()
    
    # 构建广播消息
    broadcast_message = {
        "type": "system_broadcast",
        "room_id": room_id,
        "message": message.get("content", ""),
        "sender": "系统",
        "timestamp": datetime.utcnow().isoformat()
    }
    
    # 广播消息
    await manager.broadcast_to_room(broadcast_message, room_id)
    
    return {
        "success": True,
        "message": "广播消息发送成功",
        "recipients_count": len(manager.get_room_online_users(room_id))
    }

@router.post("/broadcast/all")
async def broadcast_to_all(
    message: dict,
    current_user: User = Depends(get_current_user)
):
    """向所有在线用户广播系统消息
    
    需要超级管理员权限
    """
    # 检查权限
    if not current_user.is_super_admin():
        raise HTTPException(
            status_code=403,
            detail="需要超级管理员权限"
        )
    
    manager = get_connection_manager()
    
    # 构建广播消息
    broadcast_message = {
        "type": "global_broadcast",
        "message": message.get("content", ""),
        "sender": "系统管理员",
        "timestamp": datetime.utcnow().isoformat()
    }
    
    # 广播消息到所有用户
    await manager.broadcast_to_all(broadcast_message, current_user.tenant_id)
    
    return {
        "success": True,
        "message": "全局广播消息发送成功",
        "recipients_count": manager.get_online_users_count()
    }

@router.delete("/disconnect/{user_id}")
async def force_disconnect_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """强制断开用户连接
    
    需要管理员权限
    """
    # 检查权限
    if not current_user.is_admin():
        raise HTTPException(
            status_code=403,
            detail="需要管理员权限"
        )
    
    # 检查目标用户是否存在且属于同一租户
    target_user = db.query(User).filter(
        and_(
            User.id == user_id,
            User.tenant_id == current_user.tenant_id
        )
    ).first()
    
    if not target_user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    manager = get_connection_manager()
    
    # 检查用户是否在线
    if not manager.is_user_online(user_id):
        return {
            "success": False,
            "message": "用户当前不在线"
        }
    
    # 强制断开连接
    await manager.disconnect(user_id, db)
    
    return {
        "success": True,
        "message": f"用户 {target_user.display_name} 已被强制断开连接"
    }