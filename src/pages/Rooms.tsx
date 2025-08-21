import { useState, useEffect } from 'react'
import { toast } from 'sonner'
import { MessageSquare, Plus, Edit, Trash2, Users, Calendar } from 'lucide-react'
import { useAuthStore } from '../stores/authStore'

interface Room {
  id: string
  name: string
  description?: string
  created_at: string
  member_count: number
  is_owner: boolean
}

interface RoomMember {
  id: string
  user_id: string
  user_name: string
  user_email: string
  role: 'owner' | 'admin' | 'member'
  joined_at: string
}

export default function Rooms() {
  const [rooms, setRooms] = useState<Room[]>([])
  const [selectedRoom, setSelectedRoom] = useState<Room | null>(null)
  const [members, setMembers] = useState<RoomMember[]>([])
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [showEditModal, setShowEditModal] = useState(false)
  const [showMembersModal, setShowMembersModal] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const { token } = useAuthStore()

  const [formData, setFormData] = useState({
    name: '',
    description: ''
  })

  useEffect(() => {
    loadRooms()
  }, [])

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
      }
    } catch (error) {
      console.error('加载聊天室失败:', error)
      toast.error('加载聊天室失败')
    }
  }

  const loadMembers = async (roomId: string) => {
    try {
      const response = await fetch(`/api/rooms/${roomId}/members`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      })
      if (response.ok) {
        const data = await response.json()
        setMembers(data)
      }
    } catch (error) {
      console.error('加载成员失败:', error)
      toast.error('加载成员失败')
    }
  }

  const createRoom = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsLoading(true)

    try {
      const response = await fetch('/api/rooms', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
      })

      if (response.ok) {
        toast.success('聊天室创建成功')
        setShowCreateModal(false)
        setFormData({ name: '', description: '' })
        loadRooms()
      } else {
        toast.error('创建聊天室失败')
      }
    } catch (error) {
      console.error('创建聊天室失败:', error)
      toast.error('创建聊天室失败')
    } finally {
      setIsLoading(false)
    }
  }

  const updateRoom = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedRoom) return
    setIsLoading(true)

    try {
      const response = await fetch(`/api/rooms/${selectedRoom.id}`, {
        method: 'PUT',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
      })

      if (response.ok) {
        toast.success('聊天室更新成功')
        setShowEditModal(false)
        setFormData({ name: '', description: '' })
        setSelectedRoom(null)
        loadRooms()
      } else {
        toast.error('更新聊天室失败')
      }
    } catch (error) {
      console.error('更新聊天室失败:', error)
      toast.error('更新聊天室失败')
    } finally {
      setIsLoading(false)
    }
  }

  const deleteRoom = async (roomId: string) => {
    if (!confirm('确定要删除这个聊天室吗？此操作不可恢复。')) return

    try {
      const response = await fetch(`/api/rooms/${roomId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      })

      if (response.ok) {
        toast.success('聊天室删除成功')
        loadRooms()
      } else {
        toast.error('删除聊天室失败')
      }
    } catch (error) {
      console.error('删除聊天室失败:', error)
      toast.error('删除聊天室失败')
    }
  }

  const openEditModal = (room: Room) => {
    setSelectedRoom(room)
    setFormData({
      name: room.name,
      description: room.description || ''
    })
    setShowEditModal(true)
  }

  const openMembersModal = (room: Room) => {
    setSelectedRoom(room)
    setShowMembersModal(true)
    loadMembers(room.id)
  }

  return (
    <div className="max-w-6xl mx-auto p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">聊天室管理</h1>
          <p className="text-gray-600 mt-1">管理您的聊天室和成员</p>
        </div>
        <button
          onClick={() => setShowCreateModal(true)}
          className="btn-primary"
        >
          <Plus className="h-4 w-4 mr-2" />
          创建聊天室
        </button>
      </div>

      {/* 聊天室列表 */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {rooms.map((room) => (
          <div key={room.id} className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <div className="flex items-start justify-between mb-4">
              <div className="flex items-center">
                <MessageSquare className="h-8 w-8 text-primary-600 mr-3" />
                <div>
                  <h3 className="text-lg font-semibold text-gray-900">{room.name}</h3>
                  <p className="text-sm text-gray-500">
                    {room.description || '暂无描述'}
                  </p>
                </div>
              </div>
              {room.is_owner && (
                <div className="flex space-x-2">
                  <button
                    onClick={() => openEditModal(room)}
                    className="text-gray-400 hover:text-primary-600"
                  >
                    <Edit className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => deleteRoom(room.id)}
                    className="text-gray-400 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              )}
            </div>
            
            <div className="flex items-center justify-between text-sm text-gray-500">
              <div className="flex items-center">
                <Users className="h-4 w-4 mr-1" />
                <span>{room.member_count} 成员</span>
              </div>
              <div className="flex items-center">
                <Calendar className="h-4 w-4 mr-1" />
                <span>{new Date(room.created_at).toLocaleDateString()}</span>
              </div>
            </div>
            
            <div className="mt-4 flex space-x-2">
              <button
                onClick={() => openMembersModal(room)}
                className="btn-secondary flex-1 text-sm"
              >
                查看成员
              </button>
              {room.is_owner && (
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-primary-100 text-primary-800">
                  拥有者
                </span>
              )}
            </div>
          </div>
        ))}
      </div>

      {rooms.length === 0 && (
        <div className="text-center py-12">
          <MessageSquare className="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">暂无聊天室</h3>
          <p className="text-gray-500 mb-4">创建您的第一个聊天室开始对话</p>
          <button
            onClick={() => setShowCreateModal(true)}
            className="btn-primary"
          >
            创建聊天室
          </button>
        </div>
      )}

      {/* 创建聊天室模态框 */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h2 className="text-xl font-semibold mb-4">创建聊天室</h2>
            <form onSubmit={createRoom}>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    聊天室名称
                  </label>
                  <input
                    type="text"
                    required
                    className="input w-full"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    placeholder="请输入聊天室名称"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    描述（可选）
                  </label>
                  <textarea
                    className="input w-full h-20 resize-none"
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    placeholder="请输入聊天室描述"
                  />
                </div>
              </div>
              <div className="flex space-x-3 mt-6">
                <button
                  type="button"
                  onClick={() => {
                    setShowCreateModal(false)
                    setFormData({ name: '', description: '' })
                  }}
                  className="btn-secondary flex-1"
                >
                  取消
                </button>
                <button
                  type="submit"
                  disabled={isLoading}
                  className="btn-primary flex-1"
                >
                  {isLoading ? '创建中...' : '创建'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 编辑聊天室模态框 */}
      {showEditModal && selectedRoom && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h2 className="text-xl font-semibold mb-4">编辑聊天室</h2>
            <form onSubmit={updateRoom}>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    聊天室名称
                  </label>
                  <input
                    type="text"
                    required
                    className="input w-full"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    placeholder="请输入聊天室名称"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    描述（可选）
                  </label>
                  <textarea
                    className="input w-full h-20 resize-none"
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    placeholder="请输入聊天室描述"
                  />
                </div>
              </div>
              <div className="flex space-x-3 mt-6">
                <button
                  type="button"
                  onClick={() => {
                    setShowEditModal(false)
                    setFormData({ name: '', description: '' })
                    setSelectedRoom(null)
                  }}
                  className="btn-secondary flex-1"
                >
                  取消
                </button>
                <button
                  type="submit"
                  disabled={isLoading}
                  className="btn-primary flex-1"
                >
                  {isLoading ? '更新中...' : '更新'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 成员列表模态框 */}
      {showMembersModal && selectedRoom && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-2xl">
            <h2 className="text-xl font-semibold mb-4">{selectedRoom.name} - 成员列表</h2>
            <div className="max-h-96 overflow-y-auto">
              {members.map((member) => (
                <div key={member.id} className="flex items-center justify-between py-3 border-b border-gray-100 last:border-b-0">
                  <div className="flex items-center">
                    <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center mr-3">
                      <span className="text-sm font-medium text-primary-600">
                        {member.user_name.charAt(0).toUpperCase()}
                      </span>
                    </div>
                    <div>
                      <p className="text-sm font-medium text-gray-900">{member.user_name}</p>
                      <p className="text-xs text-gray-500">{member.user_email}</p>
                    </div>
                  </div>
                  <div className="flex items-center space-x-2">
                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                      member.role === 'owner' ? 'bg-primary-100 text-primary-800' :
                      member.role === 'admin' ? 'bg-yellow-100 text-yellow-800' :
                      'bg-gray-100 text-gray-800'
                    }`}>
                      {member.role === 'owner' ? '拥有者' :
                       member.role === 'admin' ? '管理员' : '成员'}
                    </span>
                    <span className="text-xs text-gray-500">
                      {new Date(member.joined_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-6">
              <button
                onClick={() => {
                  setShowMembersModal(false)
                  setSelectedRoom(null)
                  setMembers([])
                }}
                className="btn-secondary w-full"
              >
                关闭
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}