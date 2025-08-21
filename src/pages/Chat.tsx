import { useState, useEffect, useRef } from 'react'
import { Send, Bot, User, MessageSquare } from 'lucide-react'
import { toast } from 'sonner'
import { useAuthStore } from '../stores/authStore'

interface Message {
  id: string
  content: string
  sender_type: 'user' | 'assistant'
  sender_name: string
  created_at: string
  room_id: string
}

interface Room {
  id: string
  name: string
  description?: string
  created_at: string
}

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([])
  const [rooms, setRooms] = useState<Room[]>([])
  const [currentRoom, setCurrentRoom] = useState<Room | null>(null)
  const [newMessage, setNewMessage] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const { token } = useAuthStore()

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  useEffect(() => {
    // 加载聊天室列表
    loadRooms()
  }, [])

  useEffect(() => {
    if (currentRoom) {
      loadMessages(currentRoom.id)
    }
  }, [currentRoom])

  const loadRooms = async () => {
    try {
      const response = await fetch('/api/rooms', {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      })
      if (response.ok) {
        const data = await response.json()
        setRooms(data)
        if (data.length > 0 && !currentRoom) {
          setCurrentRoom(data[0])
        }
      }
    } catch (error) {
      console.error('加载聊天室失败:', error)
    }
  }

  const loadMessages = async (roomId: string) => {
    try {
      const response = await fetch(`/api/rooms/${roomId}/messages`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      })
      if (response.ok) {
        const data = await response.json()
        setMessages(data)
      }
    } catch (error) {
      console.error('加载消息失败:', error)
    }
  }

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newMessage.trim() || !currentRoom || isLoading) return

    const messageContent = newMessage.trim()
    setNewMessage('')
    setIsLoading(true)

    try {
      const response = await fetch(`/api/rooms/${currentRoom.id}/messages`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          content: messageContent,
          sender_type: 'user'
        })
      })

      if (response.ok) {
        const userMessage = await response.json()
        setMessages(prev => [...prev, userMessage])

        // 发送给AI助手
        const aiResponse = await fetch(`/api/rooms/${currentRoom.id}/chat`, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            message: messageContent
          })
        })

        if (aiResponse.ok) {
          const aiMessage = await aiResponse.json()
          setMessages(prev => [...prev, aiMessage])
        }
      } else {
        toast.error('发送消息失败')
      }
    } catch (error) {
      console.error('发送消息失败:', error)
      toast.error('发送消息失败')
    } finally {
      setIsLoading(false)
    }
  }

  const createRoom = async () => {
    const roomName = prompt('请输入聊天室名称:')
    if (!roomName) return

    try {
      const response = await fetch('/api/rooms', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          name: roomName,
          description: '新建聊天室'
        })
      })

      if (response.ok) {
        const newRoom = await response.json()
        setRooms(prev => [...prev, newRoom])
        setCurrentRoom(newRoom)
        toast.success('聊天室创建成功')
      } else {
        toast.error('创建聊天室失败')
      }
    } catch (error) {
      console.error('创建聊天室失败:', error)
      toast.error('创建聊天室失败')
    }
  }

  return (
    <div className="flex h-screen bg-gray-50">
      {/* 侧边栏 - 聊天室列表 */}
      <div className="w-80 bg-white border-r border-gray-200 flex flex-col">
        <div className="p-4 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-900">聊天室</h2>
            <button
              onClick={createRoom}
              className="btn-primary text-sm px-3 py-1"
            >
              新建
            </button>
          </div>
        </div>
        
        <div className="flex-1 overflow-y-auto">
          {rooms.map((room) => (
            <div
              key={room.id}
              onClick={() => setCurrentRoom(room)}
              className={`p-4 border-b border-gray-100 cursor-pointer hover:bg-gray-50 ${
                currentRoom?.id === room.id ? 'bg-primary-50 border-primary-200' : ''
              }`}
            >
              <div className="flex items-center">
                <MessageSquare className="h-5 w-5 text-gray-400 mr-3" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">
                    {room.name}
                  </p>
                  <p className="text-xs text-gray-500 truncate">
                    {room.description || '暂无描述'}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* 主聊天区域 */}
      <div className="flex-1 flex flex-col">
        {currentRoom ? (
          <>
            {/* 聊天头部 */}
            <div className="bg-white border-b border-gray-200 p-4">
              <h1 className="text-xl font-semibold text-gray-900">
                {currentRoom.name}
              </h1>
              <p className="text-sm text-gray-500">
                {currentRoom.description || '智能AI助手为您服务'}
              </p>
            </div>

            {/* 消息列表 */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {messages.map((message) => (
                <div
                  key={message.id}
                  className={`flex ${
                    message.sender_type === 'user' ? 'justify-end' : 'justify-start'
                  }`}
                >
                  <div
                    className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${
                      message.sender_type === 'user'
                        ? 'bg-primary-600 text-white'
                        : 'bg-white border border-gray-200 text-gray-900'
                    }`}
                  >
                    <div className="flex items-center mb-1">
                      {message.sender_type === 'user' ? (
                        <User className="h-4 w-4 mr-2" />
                      ) : (
                        <Bot className="h-4 w-4 mr-2" />
                      )}
                      <span className="text-xs opacity-75">
                        {message.sender_name}
                      </span>
                    </div>
                    <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                    <p className="text-xs opacity-75 mt-1">
                      {new Date(message.created_at).toLocaleTimeString()}
                    </p>
                  </div>
                </div>
              ))}
              {isLoading && (
                <div className="flex justify-start">
                  <div className="max-w-xs lg:max-w-md px-4 py-2 rounded-lg bg-white border border-gray-200">
                    <div className="flex items-center">
                      <Bot className="h-4 w-4 mr-2" />
                      <div className="flex space-x-1">
                        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.1s'}}></div>
                        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
                      </div>
                    </div>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* 消息输入框 */}
            <div className="bg-white border-t border-gray-200 p-4">
              <form onSubmit={sendMessage} className="flex space-x-4">
                <input
                  type="text"
                  value={newMessage}
                  onChange={(e) => setNewMessage(e.target.value)}
                  placeholder="输入消息..."
                  className="flex-1 input"
                  disabled={isLoading}
                />
                <button
                  type="submit"
                  disabled={isLoading || !newMessage.trim()}
                  className="btn-primary px-6"
                >
                  <Send className="h-4 w-4" />
                </button>
              </form>
            </div>
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center">
              <MessageSquare className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                选择一个聊天室开始对话
              </h3>
              <p className="text-gray-500">
                从左侧选择一个聊天室，或创建一个新的聊天室
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}