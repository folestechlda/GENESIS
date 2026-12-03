import {
  createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode,
} from 'react'
import { createPortal } from 'react-dom'
import { T } from '@/features/layout/theme'
import { setLicenseErrorHandler } from '@/lib/api'

type Variant = 'info' | 'warning' | 'danger' | 'question'

type BaseDialog = { title: string; message?: string; variant?: Variant }
type ConfirmOptions = BaseDialog & { confirmText?: string; cancelText?: string }
type AlertOptions = BaseDialog & { okText?: string }
type PromptOptions = BaseDialog & {
  placeholder?: string
  defaultValue?: string
  minLength?: number
  confirmText?: string
  cancelText?: string
}

type DialogState =
  | ({ kind: 'confirm' } & ConfirmOptions)
  | ({ kind: 'alert' } & AlertOptions)
  | ({ kind: 'prompt' } & PromptOptions)

type DialogApi = {
  confirm: (opts: ConfirmOptions) => Promise<boolean>
  alert: (opts: AlertOptions) => Promise<void>
  prompt: (opts: PromptOptions) => Promise<string | null>
}

const DialogContext = createContext<DialogApi | null>(null)

export function useDialog(): DialogApi {
  const ctx = useContext(DialogContext)
  if (!ctx) throw new Error('useDialog: <DialogProvider> em falta')
  return ctx
}

// Ícones SVG outline (18px, sem fundo, sem emoji)
function Icon({ variant }: { variant: Variant }) {
  const common = {
    width: 18, height: 18, viewBox: '0 0 24 24', fill: 'none',
    strokeWidth: 1.8, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const,
  }
  if (variant === 'danger') {
    return (
      <svg {...common} stroke="#B91C1C">
        <circle cx="12" cy="12" r="9" />
        <path d="M15 9l-6 6M9 9l6 6" />
      </svg>
    )
  }
  if (variant === 'warning') {
    return (
      <svg {...common} stroke="#B45309">
        <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
        <line x1="12" y1="9" x2="12" y2="13" />
        <line x1="12" y1="17" x2="12.01" y2="17" />
      </svg>
    )
  }
  if (variant === 'question') {
    return (
      <svg {...common} stroke={T.accent}>
        <circle cx="12" cy="12" r="9" />
        <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3" />
        <line x1="12" y1="17" x2="12.01" y2="17" />
      </svg>
    )
  }
  return (
    <svg {...common} stroke={T.accent}>
      <circle cx="12" cy="12" r="9" />
      <line x1="12" y1="16" x2="12" y2="12" />
      <line x1="12" y1="8" x2="12.01" y2="8" />
    </svg>
  )
}

export function DialogProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<DialogState | null>(null)
  const [inputValue, setInputValue] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [montado, setMontado] = useState(false)
  const resolverRef = useRef<((v: unknown) => void) | null>(null)

  useEffect(() => { setMontado(true) }, [])

  const fechar = useCallback((resultado: unknown) => {
    const r = resolverRef.current
    resolverRef.current = null
    setState(null)
    setErro(null)
    setInputValue('')
    if (r) r(resultado)
  }, [])

    const confirmFn = useCallback((opts: ConfirmOptions) => {
    console.log('[Dialog] confirm chamado:', opts.title)
    return new Promise<boolean>((resolve) => {
      if (resolverRef.current) {
        console.warn('[Dialog] já havia resolver pendente → resolve(false)')
        resolve(false)
        return
      }
      resolverRef.current = resolve as (v: unknown) => void
      console.log('[Dialog] setState → confirm')
      setState({ kind: 'confirm', ...opts })
    })
  }, [])

  const alertFn = useCallback((opts: AlertOptions) => {
    return new Promise<void>((resolve) => {
      if (resolverRef.current) { resolve(); return }
      resolverRef.current = resolve as unknown as (v: unknown) => void
      setState({ kind: 'alert', ...opts })
    })
  }, [])

  const promptFn = useCallback((opts: PromptOptions) => {
    return new Promise<string | null>((resolve) => {
      if (resolverRef.current) { resolve(null); return }
      resolverRef.current = resolve as (v: unknown) => void
      setInputValue(opts.defaultValue ?? '')
      setState({ kind: 'prompt', ...opts })
    })
  }, [])

  function submeterPrompt() {
    if (!state || state.kind !== 'prompt') return
    const min = state.minLength ?? 0
    if (inputValue.trim().length < min) {
      setErro(`Mínimo ${min} caracteres.`)
      return
    }
    fechar(inputValue)
  }

  // Registar handler de licença (para o api.ts, que está fora do React)
  useEffect(() => {
    console.log('[Dialog] montado')
    setMontado(true)
  }, [])

  useEffect(() => {
    if (!state) return
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        if (state!.kind === 'confirm') fechar(false)
        else if (state!.kind === 'prompt') fechar(null)
        else fechar(undefined)
      } else if (e.key === 'Enter') {
        if (state!.kind === 'alert') fechar(undefined)
        else if (state!.kind === 'confirm') fechar(true)
        else submeterPrompt()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state])

  const api: DialogApi = { confirm: confirmFn, alert: alertFn, prompt: promptFn }

  return (
    <DialogContext.Provider value={api}>
      {children}
      {montado && state && createPortal(
        <div
          onClick={() => {
            if (state.kind === 'confirm') fechar(false)
            else if (state.kind === 'prompt') fechar(null)
            else fechar(undefined)
          }}
          style={{
            position: 'fixed', inset: 0,
            background: 'rgba(15,23,42,0.45)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            zIndex: 9999,
          }}
        >
          <style>{`
            @keyframes dlgFade { from { opacity: 0 } to { opacity: 1 } }
            @keyframes dlgSlide { from { transform: translateY(4px); opacity: 0 } to { transform: translateY(0); opacity: 1 } }
            .dlg-fade { animation: dlgFade 100ms ease-out }
            .dlg-slide { animation: dlgSlide 120ms ease-out }
          `}</style>
          <div
            className="dlg-slide"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            style={{
              width: '100%', maxWidth: 360,
              background: '#fff',
              border: `1px solid ${T.border}`,
              borderTop: `3px solid ${
                state.variant === 'danger' ? '#B91C1C' :
                state.variant === 'warning' ? '#B45309' : T.accent
              }`,
              borderRadius: 6, padding: 16,
              boxShadow: '0 12px 32px rgba(15,23,42,0.18)',
              fontFamily: "'Open Sans', 'Segoe UI', sans-serif",
              fontSize: 13, color: T.text, boxSizing: 'border-box',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
              <Icon variant={state.variant ?? 'info'} />
              <h3 style={{ margin: 0, fontSize: 13.5, fontWeight: 600, color: T.text }}>
                {state.title}
              </h3>
            </div>

            {state.message && (
              <p style={{ margin: '0 0 12px', fontSize: 12.5, lineHeight: 1.5, color: T.textMuted }}>
                {state.message}
              </p>
            )}

            {state.kind === 'prompt' && (
              <>
                <input
                  autoFocus
                  value={inputValue}
                  onChange={(e) => { setInputValue(e.target.value); setErro(null) }}
                  placeholder={state.placeholder}
                  style={{
                    width: '100%', border: `1px solid ${T.border}`,
                    borderRadius: 4, padding: '5px 8px', fontSize: 12.5,
                    fontFamily: 'inherit', color: T.text, background: '#fff',
                    boxSizing: 'border-box', marginBottom: 6,
                  }}
                />
                {erro && (
                  <div style={{ fontSize: 11, color: '#B91C1C', marginBottom: 6 }}>{erro}</div>
                )}
              </>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 6, marginTop: 4 }}>
              {state.kind !== 'alert' && (
                <button
                  onClick={() => {
                    if (state.kind === 'confirm') fechar(false)
                    else fechar(null)
                  }}
                  style={{
                    padding: '5px 12px', fontSize: 11.5, fontWeight: 500,
                    borderRadius: 4, cursor: 'pointer',
                    background: 'transparent', color: T.textMuted,
                    border: `1px solid ${T.border}`, fontFamily: 'inherit',
                  }}
                >
                  {('cancelText' in state && state.cancelText) || 'Cancelar'}
                </button>
              )}
              <button
                onClick={() => {
                  if (state.kind === 'alert') fechar(undefined)
                  else if (state.kind === 'confirm') fechar(true)
                  else submeterPrompt()
                }}
                style={{
                  padding: '5px 12px', fontSize: 11.5, fontWeight: 500,
                  borderRadius: 4, cursor: 'pointer',
                  background: state.variant === 'danger' ? '#B91C1C' : T.accent,
                  color: '#fff', border: '1px solid transparent',
                  fontFamily: 'inherit',
                }}
              >
                {state.kind === 'alert'
                  ? ('okText' in state && state.okText) || 'OK'
                  : ('confirmText' in state && state.confirmText) || 'Confirmar'}
              </button>
            </div>
          </div>
        </div>,
        document.body,
      )}
    </DialogContext.Provider>
  )
}