from typing import Dict, List, Set, Optional, Any
from fastapi import WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import and_
import json
import asyncio
from datetime import datetime
import logging

from .database import get_db
from .models import User, Room, RoomMember, Message, Tenant
from .models.user import UserStatus
from .models.room import MemberRole
from .models.message import MessageType, MessageStatus
from .utils.security import verify_token
from .utils.validators import validate_message_content, sanitize_input

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConnectionManager:
    """WebSocket 连接管理器"""
    
    def __init__(self):
        # 存储活跃连接: {user_id: {"websocket": websocket, "rooms": set(), "last_seen": datetime}}
        self.active_connections: Dict[int, Dict[str, Any]] = {}
        # 房间订阅: {room_id: set(user_ids)}
        self.room_subscriptions: Dict[int, Set[int]] = {}
        # 用户在线状态: {user_id: bool}
        self.user_online_status: Dict[int, bool] = {}
    
    async def connect(self, websocket: WebSocket, user_id: int, db: Session):
        """建立 WebSocket 连接"""
        await websocket.accept()
        
        # 如果用户已有连接，先断开旧连接
        if user_id in self.active_connections:
            old_websocket = self.active_connections[user_id]["websocket"]
            try:
                await old_websocket.close()
            except:
                pass
        
        # 存储新连接
        self.active_connections[user_id] = {
            "websocket": websocket,
            "rooms": set(),
            "last_seen": datetime.utcnow()
        }
        
        # 更新用户在线状态
        self.user_online_status[user_id] = True
        
        # 更新数据库中的用户状态
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.status = UserStatus.ONLINE
            user.last_active_at = datetime.utcnow()
            db.commit()
        
        logger.info(f"User {user_id} connected")
        
        # 发送连接成功消息
        await self.send_personal_message({
            "type": "connection_established",
            "message": "连接建立成功",
            "timestamp": datetime.utcnow().isoformat()
        }, user_id)
    
    async def disconnect(self, user_id: int, db: Session):
        """断开 WebSocket 连接"""
        if user_id in self.active_connections:
            # 从所有房间取消订阅
            user_rooms = self.active_connections[user_id]["rooms"].copy()
            for room_id in user_rooms:
                await self.leave_room(user_id, room_id)
            
            # 移除连接
            del self.active_connections[user_id]
        
        # 更新用户在线状态
        self.user_online_status[user_id] = False
        
        # 更新数据库中的用户状态
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.status = UserStatus.OFFLINE
            user.last_active_at = datetime.utcnow()
            db.commit()
        
        logger.info(f"User {user_id} disconnected")
    
    async def join_room(self, user_id: int, room_id: int, db: Session):
        """加入房间"""
        if user_id not in self.active_connections:
            return False
        
        # 检查用户是否有权限访问房间
        user = db.query(User).filter(User.id == user_id).first()
        room = db.query(Room).filter(
            and_(
                Room.id == room_id,
                Room.tenant_id == user.tenant_id
            )
        ).first()
        
        if not room or not room.can_user_access(user):
            return False
        
        # 添加到房间订阅
        if room_id not in self.room_subscriptions:
            self.room_subscriptions[room_id] = set()
        
        self.room_subscriptions[room_id].add(user_id)
        self.active_connections[user_id]["rooms"].add(room_id)
        
        # 通知房间内其他用户
        await self.broadcast_to_room({
            "type": "user_joined",
            "room_id": room_id,
            "user_id": user_id,
            "user_name": user.display_name,
            "timestamp": datetime.utcnow().isoformat()
        }, room_id, exclude_user=user_id)
        
        logger.info(f"User {user_id} joined room {room_id}")
        return True
    
    async def leave_room(self, user_id: int, room_id: int):
        """离开房间"""
        if room_id in self.room_subscriptions:
            self.room_subscriptions[room_id].discard(user_id)
            
            # 如果房间没有用户了，删除房间订阅
            if not self.room_subscriptions[room_id]:
                del self.room_subscriptions[room_id]
        
        if user_id in self.active_connections:
            self.active_connections[user_id]["rooms"].discard(room_id)
        
        # 通知房间内其他用户
        await self.broadcast_to_room({
            "type": "user_left",
            "room_id": room_id,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        }, room_id, exclude_user=user_id)
        
        logger.info(f"User {user_id} left room {room_id}")
    
    async def send_personal_message(self, message: dict, user_id: int):
        """发送个人消息"""
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]["websocket"]
            try:
                await websocket.send_text(json.dumps(message, ensure_ascii=False))
                return True
            except Exception as e:
                logger.error(f"Failed to send message to user {user_id}: {e}")
                # 连接可能已断开，清理连接
                if user_id in self.active_connections:
                    del self.active_connections[user_id]
                return False
        return False
    
    async def broadcast_to_room(self, message: dict, room_id: int, exclude_user: Optional[int] = None):
        """向房间广播消息"""
        if room_id not in self.room_subscriptions:
            return
        
        failed_users = []
        for user_id in self.room_subscriptions[room_id].copy():
            if exclude_user and user_id == exclude_user:
                continue
            
            success = await self.send_personal_message(message, user_id)
            if not success:
                failed_users.append(user_id)
        
        # 清理失败的连接
        for user_id in failed_users:
            self.room_subscriptions[room_id].discard(user_id)
    
    async def broadcast_to_all(self, message: dict, tenant_id: int):
        """向租户内所有在线用户广播消息"""
        failed_users = []
        for user_id in list(self.active_connections.keys()):
            # 这里应该检查用户是否属于指定租户，为简化暂时跳过
            success = await self.send_personal_message(message, user_id)
            if not success:
                failed_users.append(user_id)
        
        # 清理失败的连接
        for user_id in failed_users:
            if user_id in self.active_connections:
                del self.active_connections[user_id]
    
    def get_room_online_users(self, room_id: int) -> List[int]:
        """获取房间内在线用户列表"""
        if room_id in self.room_subscriptions:
            return list(self.room_subscriptions[room_id])
        return []
    
    def get_user_rooms(self, user_id: int) -> List[int]:
        """获取用户加入的房间列表"""
        if user_id in self.active_connections:
            return list(self.active_connections[user_id]["rooms"])
        return []
    
    def is_user_online(self, user_id: int) -> bool:
        """检查用户是否在线"""
        return user_id in self.active_connections
    
    def get_online_users_count(self) -> int:
        """获取在线用户总数"""
        return len(self.active_connections)
    
    async def update_user_activity(self, user_id: int):
        """更新用户活跃时间"""
        if user_id in self.active_connections:
            self.active_connections[user_id]["last_seen"] = datetime.utcnow()

# 全局连接管理器实例
manager = ConnectionManager()

async def get_current_user_ws(websocket: WebSocket, token: str, db: Session = Depends(get_db)) -> User:
    """WebSocket 认证依赖"""
    try:
        # 验证 token
        payload = verify_token(token)
        user_id = payload.get("sub")
        
        if not user_id:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            raise HTTPException(status_code=401, detail="Invalid token")
        
        # 获取用户信息
        user = db.query(User).filter(User.id == int(user_id)).first()
        if not user or not user.is_active:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            raise HTTPException(status_code=401, detail="User not found or inactive")
        
        return user
    
    except Exception as e:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        raise HTTPException(status_code=401, detail="Authentication failed")

async def handle_websocket_message(websocket: WebSocket, user: User, data: dict, db: Session):
    """处理 WebSocket 消息"""
    try:
        message_type = data.get("type")
        
        if message_type == "join_room":
            room_id = data.get("room_id")
            if room_id:
                success = await manager.join_room(user.id, room_id, db)
                await manager.send_personal_message({
                    "type": "join_room_response",
                    "success": success,
                    "room_id": room_id,
                    "message": "加入房间成功" if success else "加入房间失败"
                }, user.id)
        
        elif message_type == "leave_room":
            room_id = data.get("room_id")
            if room_id:
                await manager.leave_room(user.id, room_id)
                await manager.send_personal_message({
                    "type": "leave_room_response",
                    "success": True,
                    "room_id": room_id,
                    "message": "离开房间成功"
                }, user.id)
        
        elif message_type == "send_message":
            await handle_send_message(user, data, db)
        
        elif message_type == "typing":
            await handle_typing_indicator(user, data)
        
        elif message_type == "ping":
            await manager.send_personal_message({
                "type": "pong",
                "timestamp": datetime.utcnow().isoformat()
            }, user.id)
            await manager.update_user_activity(user.id)
        
        else:
            await manager.send_personal_message({
                "type": "error",
                "message": f"未知的消息类型: {message_type}"
            }, user.id)
    
    except Exception as e:
        logger.error(f"Error handling WebSocket message: {e}")
        await manager.send_personal_message({
            "type": "error",
            "message": "处理消息时发生错误"
        }, user.id)

async def handle_send_message(user: User, data: dict, db: Session):
    """处理发送消息"""
    try:
        room_id = data.get("room_id")
        content = data.get("content")
        message_type = data.get("message_type", "text")
        parent_id = data.get("parent_id")
        attachments = data.get("attachments")
        mentions = data.get("mentions")
        
        if not room_id or not content:
            await manager.send_personal_message({
                "type": "send_message_response",
                "success": False,
                "message": "房间ID和消息内容不能为空"
            }, user.id)
            return
        
        # 检查房间权限
        room = db.query(Room).filter(
            and_(
                Room.id == room_id,
                Room.tenant_id == user.tenant_id,
                Room.is_active == True
            )
        ).first()
        
        if not room or not room.can_user_send_message(user):
            await manager.send_personal_message({
                "type": "send_message_response",
                "success": False,
                "message": "无权在此房间发送消息"
            }, user.id)
            return
        
        # 验证消息内容
        if not validate_message_content(content):
            await manager.send_personal_message({
                "type": "send_message_response",
                "success": False,
                "message": "消息内容格式不正确"
            }, user.id)
            return
        
        # 创建消息
        message = Message(
            room_id=room_id,
            sender_id=user.id,
            content=sanitize_input(content),
            message_type=MessageType(message_type),
            parent_id=parent_id,
            attachments=attachments,
            mentions=mentions,
            status=MessageStatus.SENT,
            created_at=datetime.utcnow()
        )
        
        db.add(message)
        db.flush()
        
        # 构建消息数据
        message_data = {
            "type": "new_message",
            "message": {
                "id": message.id,
                "room_id": room_id,
                "sender": {
                    "id": user.id,
                    "display_name": user.display_name,
                    "avatar_url": user.avatar_url
                },
                "content": message.content,
                "message_type": message.message_type.value,
                "status": message.status.value,
                "parent_id": parent_id,
                "attachments": attachments,
                "mentions": mentions,
                "reactions": {},
                "is_edited": False,
                "is_pinned": False,
                "created_at": message.created_at.isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # 广播消息到房间
        await manager.broadcast_to_room(message_data, room_id)
        
        db.commit()
        
        # 发送确认消息给发送者
        await manager.send_personal_message({
            "type": "send_message_response",
            "success": True,
            "message_id": message.id,
            "message": "消息发送成功"
        }, user.id)
    
    except Exception as e:
        db.rollback()
        logger.error(f"Error sending message: {e}")
        await manager.send_personal_message({
            "type": "send_message_response",
            "success": False,
            "message": "发送消息失败"
        }, user.id)

async def handle_typing_indicator(user: User, data: dict):
    """处理打字指示器"""
    try:
        room_id = data.get("room_id")
        is_typing = data.get("is_typing", False)
        
        if not room_id:
            return
        
        # 广播打字状态到房间（排除发送者）
        await manager.broadcast_to_room({
            "type": "typing_indicator",
            "room_id": room_id,
            "user_id": user.id,
            "user_name": user.display_name,
            "is_typing": is_typing,
            "timestamp": datetime.utcnow().isoformat()
        }, room_id, exclude_user=user.id)
    
    except Exception as e:
        logger.error(f"Error handling typing indicator: {e}")

# WebSocket 端点
async def websocket_endpoint(websocket: WebSocket, token: str, db: Session = Depends(get_db)):
    """WebSocket 主端点"""
    user = None
    try:
        # 认证用户
        user = await get_current_user_ws(websocket, token, db)
        
        # 建立连接
        await manager.connect(websocket, user.id, db)
        
        # 监听消息
        while True:
            try:
                # 接收消息
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                # 处理消息
                await handle_websocket_message(websocket, user, message_data, db)
            
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                await manager.send_personal_message({
                    "type": "error",
                    "message": "无效的JSON格式"
                }, user.id)
            except Exception as e:
                logger.error(f"Error in WebSocket loop: {e}")
                await manager.send_personal_message({
                    "type": "error",
                    "message": "处理消息时发生错误"
                }, user.id)
    
    except Exception as e:
        logger.error(f"WebSocket connection error: {e}")
    
    finally:
        # 断开连接
        if user:
            await manager.disconnect(user.id, db)

# 获取连接管理器的函数（用于其他模块）
def get_connection_manager() -> ConnectionManager:
    """获取连接管理器实例"""
    return manager