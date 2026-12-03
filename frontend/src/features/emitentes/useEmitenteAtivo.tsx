import { useEffect, useState } from 'react'

const KEY = 'genesis.emitente_ativo_id'
export const EMITENTE_CHANGED_EVENT = 'emitente-changed'

export function getEmitenteAtivoId(): number | null {
  const raw = localStorage.getItem(KEY)
  if (!raw) return null 
  const n = Number(raw)
  return Number.isFinite(n) && n > 0 ? n : null
}

export function setEmitenteAtivoId(id: number | null) {
  if (id == null) localStorage.removeItem(KEY)
  else localStorage.setItem(KEY, String(id))
  window.dispatchEvent(new Event(EMITENTE_CHANGED_EVENT))
}

export function useEmitenteAtivo() {
  const [id, setId] = useState<number | null>(() => getEmitenteAtivoId())

  useEffect(() => {
    const handler = () => setId(getEmitenteAtivoId())
    window.addEventListener(EMITENTE_CHANGED_EVENT, handler)
    window.addEventListener('storage', handler)
    return () => {
      window.removeEventListener(EMITENTE_CHANGED_EVENT, handler)
      window.removeEventListener('storage', handler)
    }
  }, [])

  return [id, setId] as const
}