import { create } from 'zustand'
import axios from 'axios'

const API_URL = '/api/v1'

interface User {
  id: number
  email: string
  username: string
  full_name: string
  role: string
}

interface AuthState {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  setUser: (user: User) => void
}

// Remove tokens persisted by older versions.
try { localStorage.removeItem('auth-storage') } catch { /* Storage may be unavailable. */ }

// Keep access tokens in memory. Reloading the page requires signing in again.
export const useAuthStore = create<AuthState>()((set) => ({
      user: null,
      token: null,
      isAuthenticated: false,

      login: async (username: string, password: string) => {
        const formData = new FormData()
        formData.append('username', username)
        formData.append('password', password)

        const response = await axios.post(`${API_URL}/auth/login`, formData)
        const { access_token } = response.data

        // Set token in axios defaults
        axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`

        // Get user info
        let user: User
        try {
          const userResponse = await axios.get(`${API_URL}/auth/me`)
          user = userResponse.data
        } catch (error) {
          delete axios.defaults.headers.common['Authorization']
          throw error
        }

        set({ 
          token: access_token, 
          user, 
          isAuthenticated: true 
        })
      },

      logout: () => {
        delete axios.defaults.headers.common['Authorization']
        set({ 
          user: null, 
          token: null, 
          isAuthenticated: false 
        })
      },

      setUser: (user: User) => {
        set({ user })
      },
 }))
