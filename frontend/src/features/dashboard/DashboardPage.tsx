import { useEffect, useState } from 'react'
import { api } from '@/lib/api'

type Stats = {
  faturas_emitidas: { total: number; mes: number; label: string }
  valor_total: { total: string; mes: string; label: string }
  clientes: { ativos: number; total: number; label: string }
  recibos: { total: number; mes: number; label: string }
  em_aberto: { faturas: number; valor: string; label: string }
}

type AtividadeRecente = {
  id: number
  tipo_documento: string
  numero_formatado: string
  cliente_nome: string
  valor: string
  data: string | null
  acao: string
  estado: string
}

type DashboardData = {
  estatisticas: Stats
  atividade_recente: AtividadeRecente[]
}

function formatMoney(v: string): string {
  const n = Number(v)
  if (Number.isNaN(n)) return v
  return n.toLocaleString('pt-MZ', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function formatNumber(v: number): string {
  return v.toLocaleString('pt-MZ')
}

function getEstadoLabel(estado: string): string {
  switch (estado) {
    case 'rascunho': return 'Rascunho'
    case 'finalizado': return 'Finalizado'
    case 'anulado': return 'Anulado'
    default: return estado
  }
}

function getEstadoClass(estado: string): string {
  switch (estado) {
    case 'finalizado': return 'text-green-700'
    case 'anulado': return 'text-red-700'
    default: return 'text-slate-600'
  }
}

function getAcaoClass(acao: string): string {
  switch (acao) {
    case 'Finalizado': return 'text-green-700'
    case 'Anulado': return 'text-red-700'
    default: return 'text-slate-700'
  }
}

export function DashboardPage() {
  const [dados, setDados] = useState<DashboardData | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [aCarregar, setACarregar] = useState(true)

  useEffect(() => {
    ;(async () => {
      try {
        const res = await api<DashboardData>('/api/dashboard')
        setDados(res)
      } catch (e) {
        setErro(e instanceof Error ? e.message : 'Erro ao carregar dashboard')
      } finally {
        setACarregar(false)
      }
    })()
  }, [])

  if (aCarregar) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-2 border-slate-800 border-t-transparent" />
      </div>
    )
  }

  if (erro || !dados) {
    return (
      <div className="text-center py-12">
        <div className="text-red-600 mb-2">{erro || 'Erro desconhecido'}</div>
        <button onClick={() => window.location.reload()} className="px-3 py-1.5 bg-slate-900 text-white rounded text-sm">
          Tentar novamente
        </button>
      </div>
    )
  }

  const { estatisticas, atividade_recente } = dados

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold text-slate-800">Dashboard</h1>

      {/* Cards de Estatísticas */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard
          label={estatisticas.faturas_emitidas.label}
          valor={formatNumber(estatisticas.faturas_emitidas.total)}
          subtitulo={`Mês: ${formatNumber(estatisticas.faturas_emitidas.mes)}`}
          icone="📄"
          cor="bg-blue-50 border-blue-200"
        />
        <StatCard
          label={estatisticas.valor_total.label}
          valor={`${formatMoney(estatisticas.valor_total.total)} MZN`}
          subtitulo={`Mês: ${formatMoney(estatisticas.valor_total.mes)} MZN`}
          icone="💰"
          cor="bg-green-50 border-green-200"
        />
        <StatCard
          label={estatisticas.clientes.label}
          valor={formatNumber(estatisticas.clientes.ativos)}
          subtitulo={`Total: ${formatNumber(estatisticas.clientes.total)}`}
          icone="👥"
          cor="bg-purple-50 border-purple-200"
        />
        <StatCard
          label={estatisticas.recibos.label}
          valor={formatNumber(estatisticas.recibos.total)}
          subtitulo={`Mês: ${formatNumber(estatisticas.recibos.mes)}`}
          icone="🧾"
          cor="bg-amber-50 border-amber-200"
        />
        <StatCard
          label={estatisticas.em_aberto.label}
          valor={`${formatMoney(estatisticas.em_aberto.valor)} MZN`}
          subtitulo={`${estatisticas.em_aberto.faturas} faturas`}
          icone="⏳"
          cor="bg-red-50 border-red-200"
        />
      </div>

      {/* Atividade Recente */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50">
          <h2 className="font-semibold text-slate-800">Actividade Recente</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left">
              <tr>
                <th className="px-4 py-2">Documento</th>
                <th className="px-4 py-2">Cliente</th>
                <th className="px-4 py-2 text-right">Valor</th>
                <th className="px-4 py-2">Ação</th>
                <th className="px-4 py-2">Estado</th>
                <th className="px-4 py-2">Data</th>
              </tr>
            </thead>
            <tbody>
              {atividade_recente.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    Sem actividade recente
                  </td>
                </tr>
              ) : (
                atividade_recente.map((a) => (
                  <tr key={a.id} className="border-t border-slate-100 hover:bg-slate-50">
                    <td className="px-4 py-2">
                      <div className="font-medium text-slate-800">
                        {a.tipo_documento} {a.numero_formatado}
                      </div>
                    </td>
                    <td className="px-4 py-2 text-slate-700">{a.cliente_nome}</td>
                    <td className="px-4 py-2 text-right font-medium">
                      {formatMoney(a.valor)} MZN
                    </td>
                    <td className="px-4 py-2">
                      <span className={getAcaoClass(a.acao)}>{a.acao}</span>
                    </td>
                    <td className="px-4 py-2">
                      <span className={`px-2 py-0.5 rounded text-xs ${getEstadoClass(a.estado)}`}>
                        {getEstadoLabel(a.estado)}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-slate-500">
                      {a.data ? new Date(a.data).toLocaleDateString('pt-MZ') : '—'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

function StatCard({ label, valor, subtitulo, icone, cor }: {
  label: string
  valor: string
  subtitulo: string
  icone: string
  cor: string
}) {
  return (
    <div className={`border rounded-lg p-4 ${cor}`}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium text-slate-600 uppercase tracking-wide">{label}</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{valor}</p>
          <p className="text-xs text-slate-500 mt-1">{subtitulo}</p>
        </div>
        <div className="text-3xl opacity-70">{icone}</div>
      </div>
    </div>
  )
}