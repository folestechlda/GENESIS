const TOKEN_KEY = 'genesis.token'
const EMITENTE_KEY = 'genesis.emitente_ativo_id'
const API_BASE_KEY = 'genesis.api_base'

// Endpoints que NÃO devem levar X-Emitente-ID
const SKIP_EMITENTE_PREFIXES = [
  '/api/auth/',
  '/api/emitentes',
  '/api/licenca/',
  '/api/health',
]

// Detecta se está a correr em modo nativo (PyWebView/Tauri) vs web dev
const isNative = () =>
  typeof window !== 'undefined' &&
  (window as any).__NATIVE__ === true

function getApiBase(): string {
  const stored = localStorage.getItem(API_BASE_KEY)
  if (stored) return stored
  // Default: nativo = localhost:8000, web = relativo (Vite proxy)
  return isNative() ? 'http://127.0.0.1:8000' : ''
}

export function setApiBase(base: string) {
  localStorage.setItem(API_BASE_KEY, base.replace(/\/$/, ''))
}

export function getApiBaseUrl(): string {
  return getApiBase()
}

// Handler registado pelo DialogProvider para o erro de licença
let _onLicenseError: ((msg: string) => void) | null = null

export function setLicenseErrorHandler(handler: ((msg: string) => void) | null) {
  _onLicenseError = handler
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(t: string | null) {
  if (t) localStorage.setItem(TOKEN_KEY, t)
  else localStorage.removeItem(TOKEN_KEY)
}

export function getEmitenteAtivoId(): number | null {
  const raw = localStorage.getItem(EMITENTE_KEY)
  if (!raw) return null
  const n = Number(raw)
  return Number.isFinite(n) && n > 0 ? n : null
}

export function setEmitenteAtivoId(id: number | null) {
  if (id === null) {
    localStorage.removeItem(EMITENTE_KEY)
  } else {
    localStorage.setItem(EMITENTE_KEY, String(id))
  }
}

function _authHeaders(): Record<string, string> {
  const headers: Record<string, string> = {}
  const token = getToken()
  if (token) headers['Authorization'] = `Bearer ${token}`
  const eid = getEmitenteAtivoId()
  if (eid) headers['X-Emitente-ID'] = String(eid)
  return headers
}

export async function api<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  }

  const token = getToken()
  if (token) headers['Authorization'] = `Bearer ${token}`

  const skipEmitente = SKIP_EMITENTE_PREFIXES.some((p) => endpoint.startsWith(p))
  if (!skipEmitente && !headers['X-Emitente-ID']) {
    const eid = getEmitenteAtivoId()
    if (eid) headers['X-Emitente-ID'] = String(eid)
  }

  if (options.body && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json'
  }

  const base = getApiBase()
  const url = endpoint.startsWith('http') ? endpoint : `${base}${endpoint}`

  const res = await fetch(url, { ...options, headers })

  if (res.status === 403) {
    const clone = res.clone()
    try {
      const data = await clone.json()
      if (data.detail && data.detail.includes('Licenca')) {
        const msg =
          'A sua licença expirou ou é inválida. O sistema está em modo de leitura. ' +
          'Por favor, contacte o fornecedor para renovar.'
        if (_onLicenseError) _onLicenseError(msg)
        throw new Error('Licença expirada')
      }
    } catch {
      /* ignorar */
    }
  }

  if (!res.ok) {
    const txt = await res.text()
    let msg = txt
    try {
      const j = JSON.parse(txt)
      if (j.detail) msg = j.detail
    } catch {
      /* ignorar */
    }
    throw new Error(msg || `HTTP ${res.status}`)
  }

  if (res.status === 204) return null as T
  return res.json()
}

export type MeUser = {
  id: number
  username: string
  nome_completo: string
  perfil: 'administrador' | 'faturacao' | 'contabilista' | 'auditor'
  ativo: boolean
  criado_em: string
}

export type EmitenteLite = {
  id: number
  nome: string
  nuit: string
  db_filename: string
  ativo: boolean
  criado_em: string
}

export type LoginResponse = {
  access_token: string
  token_type: string
  utilizador: MeUser
  emitentes: EmitenteLite[]
}

export async function login(username: string, password: string): Promise<LoginResponse> {
  const body = new URLSearchParams({ username, password })
  const base = getApiBase()
  const res = await fetch(`${base}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body,
  })
  if (!res.ok) {
    let detalhe = 'Credenciais inválidas'
    try {
      const data = await res.json()
      detalhe = data?.detail ?? detalhe
    } catch {
      /* ignorar */
    }
    throw new Error(detalhe)
  }
  return (await res.json()) as LoginResponse
}

/** Abre um PDF numa nova aba para impressão/visualização nativa. */
export async function openPdf(path: string): Promise<void> {
  const base = getApiBase()
  const apiUrl = path.startsWith('http') ? path : `${base}${path}`
  window.open(apiUrl, '_blank')
}

/** Descarrega um PDF com diálogo "Guardar como" para escolher pasta. */
export async function downloadPdf(path: string, fallbackFilename: string = 'documento.pdf'): Promise<void> {
  const base = getApiBase()
  const apiUrl = path.startsWith('http') ? path : `${base}${path}`
  const res = await fetch(apiUrl, { headers: _authHeaders() })
  if (!res.ok) {
    const txt = await res.text()
    let msg = txt
    try {
      const j = JSON.parse(txt)
      if (j.detail) msg = j.detail
    } catch {
      /* ignorar */
    }
    throw new Error(msg || `HTTP ${res.status}`)
  }
  const blob = await res.blob()

  // Extrai filename do Content-Disposition
  const cd = res.headers.get('Content-Disposition') || ''
  let filename = fallbackFilename
  const m =
    /filename\*=UTF-8''([^;]+)/i.exec(cd) ||
    /filename="([^"]+)"/i.exec(cd) ||
    /filename=([^;]+)/i.exec(cd)
  if (m) filename = decodeURIComponent(m[1].trim().replace(/^"|"$/g, ''))

  // Tenta usar File System Access API para escolher pasta
  if ('showSaveFilePicker' in window) {
    try {
      const handle = await (window as any).showSaveFilePicker({
        suggestedName: filename,
        types: [{ description: 'PDF Document', accept: { 'application/pdf': ['.pdf'] } }],
      })
      const writable = await handle.createWritable()
      await writable.write(blob)
      await writable.close()
      return
    } catch (e: any) {
      if (e.name !== 'AbortError') throw e
      // utilizador cancelou - cai no fallback
    }
  }

  // Fallback: download automático
  const blobUrl = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = blobUrl
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(blobUrl), 30000)
}

/** Descarrega um ficheiro, respeitando o Content-Disposition do backend. */
export async function downloadWithAuth(
  path: string,
  fallbackFilename: string,
): Promise<void> {
  const base = getApiBase()
  const apiUrl = path.startsWith('http') ? path : `${base}${path}`
  const res = await fetch(apiUrl, { headers: _authHeaders() })
  if (!res.ok) {
    const txt = await res.text()
    let msg = txt
    try {
      const j = JSON.parse(txt)
      if (j.detail) msg = j.detail
    } catch {
      /* ignorar */
    }
    throw new Error(msg || `HTTP ${res.status}`)
  }
  const blob = await res.blob()

  const cd = res.headers.get('Content-Disposition') || ''
  let filename = fallbackFilename
  const m =
    /filename\*=UTF-8''([^;]+)/i.exec(cd) ||
    /filename="([^"]+)"/i.exec(cd) ||
    /filename=([^;]+)/i.exec(cd)
  if (m) filename = decodeURIComponent(m[1].trim().replace(/^"|"$/g, ''))

  const blobUrl = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = blobUrl
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(blobUrl), 30000)
}