import { T } from '@/features/layout/theme'
import { EmitenteSelector } from '@/features/emitentes/EmitenteSelector'

export function StatusBar() {
  return (
    <footer
      style={{
        background: T.sectionBg,
        borderTop: `1px solid ${T.border}`,
        padding: '6px 16px',
        display: 'flex',
        gap: 24,
        flexWrap: 'wrap',
        alignItems: 'center',
        fontSize: 12,
        color: T.textMuted,
        flexShrink: 0,
      }}
    >
      <EmitenteSelector />
      <span>● Modo offline</span>
      <span>Cópia local em dia</span>
      <span>Aviso: submissão mensal pendente</span>
    </footer>
  )
}