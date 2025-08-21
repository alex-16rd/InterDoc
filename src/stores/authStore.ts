import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface User {
  id: string
  email: string
  display_name: string
  avatar_url?: string
  role: 'user' | 'admin' | 'tenant_admin'
  tenant_id: string
}

interface Tenant {
  id: string
  name: string
  domain: string
  plan: 'basic' | 'pro' | 'enterprise'
}

interface AuthState {
  user: User | null
  tenant: Tenant | null
  token: string | null
  isLoading: boolean
  login: (email: string, password: string, tenantId?: string) => Promise<void>
  register: (email: string, password: string, displayName: string, tenantId?: string) => Promise<void>
  logout: () => void
  checkAuth: () => Promise<void>
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      tenant: null,
      token: null,
      isLoading: false,

      login: async (email: string, password: string, tenantId?: string) => {
        set({ isLoading: true })
        try {
          const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email, password, tenant_id: tenantId }),
          })

          if (!response.ok) {
            throw new Error('登录失败')
          }

          const data = await response.json()
          set({
            user: data.user,
            tenant: data.tenant,
            token: data.access_token,
            isLoading: false,
          })
        } catch (error) {
          set({ isLoading: false })
          throw error
        }
      },

      register: async (email: string, password: string, displayName: string, tenantId?: string) => {
        set({ isLoading: true })
        try {
          const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              email,
              password,
              display_name: displayName,
              tenant_id: tenantId,
            }),
          })

          if (!response.ok) {
            throw new Error('注册失败')
          }

          const data = await response.json()
          set({
            user: data.user,
            tenant: data.tenant,
            token: data.access_token,
            isLoading: false,
          })
        } catch (error) {
          set({ isLoading: false })
          throw error
        }
      },

      logout: () => {
        set({ user: null, tenant: null, token: null })
      },

      checkAuth: async () => {
        const { token } = get()
        if (!token) return

        try {
          const response = await fetch('/api/auth/me', {
            headers: {
              Authorization: `Bearer ${token}`,
            },
          })

          if (!response.ok) {
            set({ user: null, tenant: null, token: null })
            return
          }

          const data = await response.json()
          set({ user: data.user, tenant: data.tenant })
        } catch (error) {
          set({ user: null, tenant: null, token: null })
        }
      },
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({ token: (state as AuthState).token }),
    }
  )
)