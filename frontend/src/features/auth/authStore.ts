import { create } from 'zustand'
import { api, setToken, type EmitenteLite, type LoginResponse } from '@/lib/api'

export type Perfil = 'administrador' | 'faturacao' | 'contabilista' | 'auditor'

export type Utilizador = {
  id: number
  username: string
  nome_completo: string
  perfil: Perfil
  ativo: boolean
  criado_em: string
}

type MeResponse = {
  utilizador: Utilizador
  emitentes: EmitenteLite[]
}

type AuthState = {
  user: Utilizador | null
  emitentes: EmitenteLite[]
  carregado: boolean
  login: (resp: LoginResponse) => Promise<void>
  logout: () => void
  carregar: () => Promise<void>
}

export const useAuth = create<AuthState>((set) => ({
  user: null,
  emitentes: [],
  carregado: false,
  login: async (resp) => {
    setToken(resp.access_token)
    set({ user: resp.utilizador, emitentes: resp.emitentes, carregado: true })
  },
  logout: () => {
    setToken(null)
    set({ user: null, emitentes: [], carregado: true })
  },
  carregar: async () => {
    try {
      const me = await api<MeResponse>('/api/auth/me')
      set({ user: me.utilizador, emitentes: me.emitentes, carregado: true })
    } catch {
      set({ user: null, emitentes: [], carregado: true })
    }
  },
}))