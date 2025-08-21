// 用户相关类型
export interface User {
  id: string
  tenant_id: string
  email: string
  display_name: string
  role: 'admin' | 'user'
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Tenant {
  id: string
  name: string
  domain?: string
  settings: Record<string, any>
  is_active: boolean
  created_at: string
  updated_at: string
}

// 聊天室相关类型
export interface Room {
  id: string
  tenant_id: string
  name: string
  description?: string
  type: 'public' | 'private' | 'direct'
  created_by: string
  is_active: boolean
  created_at: string
  updated_at: string
  member_count?: number
  last_message?: Message
}

export interface RoomMember {
  id: string
  room_id: string
  user_id: string
  role: 'admin' | 'member'
  joined_at: string
  user?: User
}

// 消息相关类型
export interface Message {
  id: string
  room_id: string
  user_id: string
  content: string
  message_type: 'text' | 'image' | 'file' | 'system'
  metadata?: Record<string, any>
  created_at: string
  updated_at: string
  user?: User
  is_read?: boolean
}

export interface MessageRead {
  id: string
  message_id: string
  user_id: string
  read_at: string
}

// API 响应类型
export interface ApiResponse<T = any> {
  success: boolean
  data?: T
  message?: string
  error?: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}

// 认证相关类型
export interface LoginRequest {
  email: string
  password: string
  tenant_id?: string
}

export interface RegisterRequest {
  email: string
  password: string
  display_name: string
  tenant_id?: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: User
  tenant: Tenant
}

// WebSocket 消息类型
export interface WebSocketMessage {
  type: 'message' | 'user_joined' | 'user_left' | 'typing' | 'error' | 'system'
  data: any
  room_id?: string
  user_id?: string
  timestamp: string
}

// 聊天室创建/更新类型
export interface CreateRoomRequest {
  name: string
  description?: string
  type: 'public' | 'private' | 'direct'
  member_ids?: string[]
}

export interface UpdateRoomRequest {
  name?: string
  description?: string
  is_active?: boolean
}

// 消息发送类型
export interface SendMessageRequest {
  content: string
  message_type?: 'text' | 'image' | 'file'
  metadata?: Record<string, any>
}

// 用户设置类型
export interface UserSettings {
  display_name: string
  email: string
  notifications: {
    email_notifications: boolean
    push_notifications: boolean
    message_notifications: boolean
  }
  preferences: {
    theme: 'light' | 'dark' | 'system'
    language: 'zh' | 'en'
    timezone: string
  }
}

// 仪表盘统计类型
export interface DashboardStats {
  total_users: number
  active_users: number
  total_rooms: number
  active_rooms: number
  total_messages: number
  messages_today: number
  user_growth: number
  message_growth: number
}

export interface ActivityData {
  date: string
  messages: number
  users: number
}

export interface RoomStats {
  room_id: string
  room_name: string
  member_count: number
  message_count: number
  last_activity: string
}

// 错误类型
export interface ApiError {
  detail: string
  code?: string
  field?: string
}

// 文件上传类型
export interface FileUpload {
  file: File
  room_id: string
  message_type: 'image' | 'file'
}

export interface UploadResponse {
  file_id: string
  file_name: string
  file_size: number
  file_type: string
  file_url: string
}

// LLM 集成类型
export interface LLMRequest {
  message: string
  room_id: string
  context?: Message[]
  model?: string
}

export interface LLMResponse {
  response: string
  model: string
  usage?: {
    prompt_tokens: number
    completion_tokens: number
    total_tokens: number
  }
}

// 搜索类型
export interface SearchRequest {
  query: string
  room_id?: string
  user_id?: string
  message_type?: string
  start_date?: string
  end_date?: string
  limit?: number
  offset?: number
}

export interface SearchResponse {
  messages: Message[]
  total: number
  query: string
}

// 通知类型
export interface Notification {
  id: string
  user_id: string
  type: 'message' | 'mention' | 'room_invite' | 'system'
  title: string
  content: string
  data?: Record<string, any>
  is_read: boolean
  created_at: string
}

// 邀请类型
export interface InviteRequest {
  email: string
  room_id?: string
  role?: 'admin' | 'member'
  message?: string
}

export interface Invite {
  id: string
  tenant_id: string
  email: string
  room_id?: string
  role: 'admin' | 'member'
  invited_by: string
  message?: string
  status: 'pending' | 'accepted' | 'rejected' | 'expired'
  expires_at: string
  created_at: string
  updated_at: string
}

// 系统配置类型
export interface SystemConfig {
  max_file_size: number
  allowed_file_types: string[]
  max_room_members: number
  message_retention_days: number
  enable_llm: boolean
  llm_models: string[]
  default_llm_model: string
}

// 导出所有类型的联合类型
export type EntityType = User | Tenant | Room | Message | RoomMember | MessageRead | Notification | Invite
export type RequestType = LoginRequest | RegisterRequest | CreateRoomRequest | UpdateRoomRequest | SendMessageRequest | InviteRequest | SearchRequest | LLMRequest
export type ResponseType = AuthResponse | ApiResponse | PaginatedResponse<any> | UploadResponse | LLMResponse | SearchResponse