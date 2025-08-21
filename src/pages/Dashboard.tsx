import { useState, useEffect } from 'react'
import { toast } from 'sonner'
import { 
  Users, 
  MessageSquare, 
  TrendingUp, 
  Activity,
  Clock,
  BarChart3,
  PieChart,
  ArrowUpRight,
  ArrowDownRight
} from 'lucide-react'
import { useAuthStore } from '../stores/authStore'

interface DashboardStats {
  total_users: number
  active_users: number
  total_rooms: number
  active_rooms: number
  total_messages: number
  messages_today: number
  user_growth: number
  message_growth: number
}

interface ActivityData {
  date: string
  messages: number
  users: number
}

interface RoomStats {
  room_id: string
  room_name: string
  member_count: number
  message_count: number
  last_activity: string
}

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats>({
    total_users: 0,
    active_users: 0,
    total_rooms: 0,
    active_rooms: 0,
    total_messages: 0,
    messages_today: 0,
    user_growth: 0,
    message_growth: 0
  })
  
  const [activityData, setActivityData] = useState<ActivityData[]>([])
  const [topRooms, setTopRooms] = useState<RoomStats[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const { user, token } = useAuthStore()

  useEffect(() => {
    loadDashboardData()
  }, [])

  const loadDashboardData = async () => {
    setIsLoading(true)
    try {
      // 加载统计数据
      const [statsRes, activityRes, roomsRes] = await Promise.all([
        fetch('/api/dashboard/stats', {
          headers: { 'Authorization': `Bearer ${token}` }
        }),
        fetch('/api/dashboard/activity', {
          headers: { 'Authorization': `Bearer ${token}` }
        }),
        fetch('/api/dashboard/top-rooms', {
          headers: { 'Authorization': `Bearer ${token}` }
        })
      ])

      if (statsRes.ok) {
        const statsData = await statsRes.json()
        setStats(statsData)
      }

      if (activityRes.ok) {
        const activityData = await activityRes.json()
        setActivityData(activityData)
      }

      if (roomsRes.ok) {
        const roomsData = await roomsRes.json()
        setTopRooms(roomsData)
      }
    } catch (error) {
      console.error('加载仪表盘数据失败:', error)
      toast.error('加载数据失败')
    } finally {
      setIsLoading(false)
    }
  }

  const formatNumber = (num: number) => {
    if (num >= 1000000) {
      return (num / 1000000).toFixed(1) + 'M'
    }
    if (num >= 1000) {
      return (num / 1000).toFixed(1) + 'K'
    }
    return num.toString()
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('zh-CN', {
      month: 'short',
      day: 'numeric'
    })
  }

  const formatTime = (dateString: string) => {
    return new Date(dateString).toLocaleString('zh-CN', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  if (isLoading) {
    return (
      <div className="p-6">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-32 bg-gray-200 rounded-lg"></div>
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="h-64 bg-gray-200 rounded-lg"></div>
            <div className="h-64 bg-gray-200 rounded-lg"></div>
          </div>
        </div>
      </div>
    )
  }

  const statCards = [
    {
      title: '总用户数',
      value: stats.total_users,
      change: stats.user_growth,
      icon: Users,
      color: 'bg-blue-500'
    },
    {
      title: '活跃用户',
      value: stats.active_users,
      change: 0,
      icon: Activity,
      color: 'bg-green-500'
    },
    {
      title: '聊天室数',
      value: stats.total_rooms,
      change: 0,
      icon: MessageSquare,
      color: 'bg-purple-500'
    },
    {
      title: '今日消息',
      value: stats.messages_today,
      change: stats.message_growth,
      icon: TrendingUp,
      color: 'bg-orange-500'
    }
  ]

  return (
    <div className="p-6">
      {/* 页面标题 */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">仪表盘</h1>
        <p className="text-gray-600 mt-1">欢迎回来，{user?.display_name || user?.email}</p>
      </div>

      {/* 统计卡片 */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {statCards.map((card, index) => {
          const Icon = card.icon
          const isPositive = card.change >= 0
          return (
            <div key={index} className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">{card.title}</p>
                  <p className="text-2xl font-bold text-gray-900 mt-1">
                    {formatNumber(card.value)}
                  </p>
                  {card.change !== 0 && (
                    <div className={`flex items-center mt-2 text-sm ${
                      isPositive ? 'text-green-600' : 'text-red-600'
                    }`}>
                      {isPositive ? (
                        <ArrowUpRight className="h-4 w-4 mr-1" />
                      ) : (
                        <ArrowDownRight className="h-4 w-4 mr-1" />
                      )}
                      {Math.abs(card.change)}%
                    </div>
                  )}
                </div>
                <div className={`${card.color} p-3 rounded-lg`}>
                  <Icon className="h-6 w-6 text-white" />
                </div>
              </div>
            </div>
          )
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* 活动趋势图 */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">活动趋势</h2>
            <BarChart3 className="h-5 w-5 text-gray-400" />
          </div>
          
          {activityData.length > 0 ? (
            <div className="space-y-4">
              {activityData.slice(-7).map((item, index) => {
                const maxMessages = Math.max(...activityData.map(d => d.messages))
                const messagePercent = (item.messages / maxMessages) * 100
                const maxUsers = Math.max(...activityData.map(d => d.users))
                const userPercent = (item.users / maxUsers) * 100
                
                return (
                  <div key={index} className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">{formatDate(item.date)}</span>
                      <span className="text-gray-900 font-medium">
                        {item.messages} 消息 · {item.users} 用户
                      </span>
                    </div>
                    <div className="space-y-1">
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-blue-500 h-2 rounded-full transition-all duration-300"
                          style={{ width: `${messagePercent}%` }}
                        ></div>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-green-500 h-2 rounded-full transition-all duration-300"
                          style={{ width: `${userPercent}%` }}
                        ></div>
                      </div>
                    </div>
                  </div>
                )
              })}
              <div className="flex items-center justify-center space-x-4 text-xs text-gray-500 mt-4">
                <div className="flex items-center">
                  <div className="w-3 h-3 bg-blue-500 rounded-full mr-1"></div>
                  消息数量
                </div>
                <div className="flex items-center">
                  <div className="w-3 h-3 bg-green-500 rounded-full mr-1"></div>
                  活跃用户
                </div>
              </div>
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              <BarChart3 className="h-12 w-12 mx-auto mb-2 opacity-50" />
              <p>暂无活动数据</p>
            </div>
          )}
        </div>

        {/* 热门聊天室 */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">热门聊天室</h2>
            <PieChart className="h-5 w-5 text-gray-400" />
          </div>
          
          {topRooms.length > 0 ? (
            <div className="space-y-4">
              {topRooms.map((room, index) => (
                <div key={room.room_id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center space-x-3">
                    <div className="flex-shrink-0">
                      <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
                        <span className="text-sm font-medium text-primary-700">
                          #{index + 1}
                        </span>
                      </div>
                    </div>
                    <div>
                      <h3 className="text-sm font-medium text-gray-900">
                        {room.room_name}
                      </h3>
                      <p className="text-xs text-gray-500">
                        {room.member_count} 成员 · {room.message_count} 消息
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="flex items-center text-xs text-gray-500">
                      <Clock className="h-3 w-3 mr-1" />
                      {formatTime(room.last_activity)}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              <MessageSquare className="h-12 w-12 mx-auto mb-2 opacity-50" />
              <p>暂无聊天室数据</p>
            </div>
          )}
        </div>
      </div>

      {/* 快速操作 */}
      <div className="mt-8">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">快速操作</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <button className="p-4 bg-white rounded-lg shadow-sm border border-gray-200 hover:shadow-md transition-shadow text-left">
            <div className="flex items-center space-x-3">
              <div className="p-2 bg-blue-100 rounded-lg">
                <Users className="h-5 w-5 text-blue-600" />
              </div>
              <div>
                <h3 className="font-medium text-gray-900">用户管理</h3>
                <p className="text-sm text-gray-500">管理系统用户</p>
              </div>
            </div>
          </button>
          
          <button className="p-4 bg-white rounded-lg shadow-sm border border-gray-200 hover:shadow-md transition-shadow text-left">
            <div className="flex items-center space-x-3">
              <div className="p-2 bg-green-100 rounded-lg">
                <MessageSquare className="h-5 w-5 text-green-600" />
              </div>
              <div>
                <h3 className="font-medium text-gray-900">聊天室管理</h3>
                <p className="text-sm text-gray-500">创建和管理聊天室</p>
              </div>
            </div>
          </button>
          
          <button className="p-4 bg-white rounded-lg shadow-sm border border-gray-200 hover:shadow-md transition-shadow text-left">
            <div className="flex items-center space-x-3">
              <div className="p-2 bg-purple-100 rounded-lg">
                <Activity className="h-5 w-5 text-purple-600" />
              </div>
              <div>
                <h3 className="font-medium text-gray-900">系统监控</h3>
                <p className="text-sm text-gray-500">查看系统状态</p>
              </div>
            </div>
          </button>
        </div>
      </div>
    </div>
  )
}