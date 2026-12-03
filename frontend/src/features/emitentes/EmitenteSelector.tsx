import { useAuth } from '@/features/auth/authStore'
import { useDialog } from '@/components/Dialog'
import { T } from '@/features/layout/theme'
import { setEmitenteAtivoId, useEmitenteAtivo } from './useEmitenteAtivo'

export function EmitenteSelector({ variant = 'footer' }: { variant?: 'footer' | 'menu' }) {
  const emitentes = useAuth((s) => s.emitentes)
  const [ativoId] = useEmitenteAtivo()
  const dialog = useDialog()

  async function trocar(id: number) {
    const ok = await dialog.confirm({
      title: 'Mudar de emitente?',
      message: 'A página vai recarregar para carregar os dados deste emitente.',
      confirmText: 'Mudar',
      variant: 'question',
    })
    if (!ok) return
    setEmitenteAtivoId(id)
    setTimeout(() => window.location.reload(), 50)
  }

  if (variant === 'footer') {
    if (emitentes.length === 0) return <span>Sem emitentes</span>
    if (emitentes.length === 1) return <span>Emitente: {emitentes[0].nome}</span>
    return (
      <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        <span>Emitente:</span>
        <select
          value={ativoId ?? ''}
          onChange={(e) => e.target.value && trocar(Number(e.target.value))}
          style={{
            border: `1px solid ${T.border}`, borderRadius: 4, padding: '2px 6px',
            fontSize: 12, background: '#fff', color: T.text,
            fontFamily: 'inherit', cursor: 'pointer',
          }}
        >
          {emitentes.map((e) => <option key={e.id} value={e.id}>{e.nome}</option>)}
        </select>
      </label>
    )
  }

  if (emitentes.length === 0) {
    return (
      <div style={{ padding: '9px 16px 9px 28px', fontSize: 11, color: T.textMuted, fontStyle: 'italic' }}>
        Sem emitentes
      </div>
    )
  }
  if (emitentes.length === 1) {
    return (
      <div style={{ padding: '9px 16px 9px 28px', fontSize: 12, color: T.textMuted }}>
        Emitente: <strong style={{ color: T.text }}>{emitentes[0].nome}</strong>
      </div>
    )
  }
  return (
    <div style={{ padding: '4px 16px 8px 28px' }}>
      <div style={{ fontSize: 10, color: T.textMuted, textTransform: 'uppercase', letterSpacing: 0.4, marginBottom: 4 }}>
        Emitente ativo
      </div>
      <select
        value={ativoId ?? ''}
        onChange={(e) => e.target.value && trocar(Number(e.target.value))}
        style={{
          width: '100%', border: `1px solid ${T.border}`, borderRadius: 4,
          padding: '4px 6px', fontSize: 12, background: '#fff', color: T.text,
          fontFamily: 'inherit', cursor: 'pointer', boxSizing: 'border-box',
        }}
      >
        {emitentes.map((e) => <option key={e.id} value={e.id}>{e.nome}</option>)}
      </select>
    </div>
  )
}