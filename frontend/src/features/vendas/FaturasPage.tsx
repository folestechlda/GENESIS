import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import type { Documento, EstadoDocumento, Serie } from './types'
import { api, downloadPdf } from '@/lib/api'
import { useDialog } from '@/components/Dialog'

function formatMoney(v: string): string {
  const n = Number(v)
  if (Number.isNaN(n)) return v
  return n.toLocaleString('pt-MZ', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function stateLabel(estado: EstadoDocumento) {
  switch (estado) {
    case 'rascunho':
      return <span className="px-2 py-0.5 rounded text-xs bg-slate-100 text-slate-700">Rascunho</span>
    case 'finalizado':
      return <span className="px-2 py-0.5 rounded text-xs bg-green-100 text-green-700">Finalizado</span>
    case 'anulado':
      return <span className="px-2 py-0.5 rounded text-xs bg-red-100 text-red-700">Anulado</span>
  }
}

export function FaturasPage() {
  const navigate = useNavigate()
  const dialog = useDialog()
  const [lista, setLista] = useState<Documento[]>([])
  const [series, setSeries] = useState<Serie[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [busca, setBusca] = useState('')
  const [serieId, setSerieId] = useState('')
  const [estado, setEstado] = useState('')
  const [dataInicio, setDataInicio] = useState('')
  const [dataFim, setDataFim] = useState('')

  async function verPdf(docId: number) {
    try {
      await downloadPdf(`/api/documentos/${docId}/pdf`)
    } catch (e) {
      await dialog.alert({
        title: 'Erro ao gerar PDF',
        message: e instanceof Error ? e.message : 'Erro',
        variant: 'danger',
        okText: 'Fechar',
      })
    }
  }

  async function carregarSeries() {
    try {
      const ss = await api<Serie[]>('/api/series?apenas_ativos=true')
      setSeries(ss.filter(s => ['FT', 'VD', 'FS'].includes(s.tipo_documento)))
    } catch {
      // ignora
    }
  }

  async function carregar() {
    try {
      const params = new URLSearchParams()
      if (busca.trim()) params.set('q', busca.trim())
      if (serieId) params.set('serie_id', serieId)
      if (estado) params.set('estado', estado)
      if (dataInicio) params.set('data_inicio', dataInicio)
      if (dataFim) params.set('data_fim', dataFim)
      const url = `/api/documentos?${params.toString()}`
      const dados = await api<Documento[]>(url)

      const TIPOS_FATURA = ['FT', 'VD', 'FS']
      const base = dados.filter((d) => TIPOS_FATURA.includes(d.tipo_documento))

      const filtrados = busca.trim()
        ? base.filter(
            (d) =>
              d.numero_formatado.toLowerCase().includes(busca.toLowerCase()) ||
              d.cliente_nome.toLowerCase().includes(busca.toLowerCase()) ||
              d.cliente_nuit.includes(busca),
          )
        : base
      setLista(filtrados)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro')
    }
  }

  useEffect(() => {
    carregarSeries()
  }, [])

  useEffect(() => {
    const t = setTimeout(carregar, 250)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [busca, serieId, estado, dataInicio, dataFim])

  const limparFiltros = () => {
    setBusca('')
    setSerieId('')
    setEstado('')
    setDataInicio('')
    setDataFim('')
  }

  const temFiltros = busca || serieId || estado || dataInicio || dataFim

  return (
    <div>
      <div className="flex items-center justify-between gap-3 mb-4">
        <h1 className="text-lg font-semibold text-slate-800">Faturas</h1>
        <button
          onClick={() => navigate('/vendas/faturas/nova')}
          className="px-3 py-1.5 bg-slate-900 text-white rounded text-sm hover:bg-slate-800"
        >
          Nova fatura
        </button>
      </div>

      {/* Barra de Filtros */}
      <div className="bg-white border border-slate-200 rounded-lg p-4 mb-4 space-y-4">
        <div className="flex flex-wrap items-end gap-3">
          <div className="flex-1 min-w-[200px]">
            <label className="block text-xs font-medium text-slate-600 mb-1">Buscar</label>
            <input
              className="w-full border border-slate-300 rounded px-3 py-2 text-sm"
              placeholder="Número, cliente ou NUIT"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
            />
          </div>

          <div className="min-w-[160px]">
            <label className="block text-xs font-medium text-slate-600 mb-1">Série</label>
            <select
              value={serieId}
              onChange={(e) => setSerieId(e.target.value)}
              className="w-full border border-slate-300 rounded px-3 py-2 text-sm"
            >
              <option value="">Todas as séries</option>
              {series.map((s) => (
                <option key={s.id} value={s.id}>{s.prefixo}</option>
              ))}
            </select>
          </div>

          <div className="min-w-[140px]">
            <label className="block text-xs font-medium text-slate-600 mb-1">Estado</label>
            <select
              value={estado}
              onChange={(e) => setEstado(e.target.value)}
              className="w-full border border-slate-300 rounded px-3 py-2 text-sm"
            >
              <option value="">Todos</option>
              <option value="rascunho">Rascunho</option>
              <option value="finalizado">Finalizado</option>
              <option value="anulado">Anulado</option>
            </select>
          </div>

          <div className="min-w-[140px]">
            <label className="block text-xs font-medium text-slate-600 mb-1">Data Início</label>
            <input
              type="date"
              value={dataInicio}
              onChange={(e) => setDataInicio(e.target.value)}
              className="w-full border border-slate-300 rounded px-3 py-2 text-sm"
            />
          </div>

          <div className="min-w-[140px]">
            <label className="block text-xs font-medium text-slate-600 mb-1">Data Fim</label>
            <input
              type="date"
              value={dataFim}
              onChange={(e) => setDataFim(e.target.value)}
              className="w-full border border-slate-300 rounded px-3 py-2 text-sm"
            />
          </div>

          <div className="flex items-end gap-2">
            <button
              onClick={limparFiltros}
              disabled={!temFiltros}
              className="px-3 py-2 border border-slate-300 rounded text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Limpar
            </button>
          </div>
        </div>

        {temFiltros && (
          <div className="pt-2 border-t border-slate-100 flex items-center justify-between">
            <span className="text-xs text-slate-500">Filtros ativos</span>
            <button onClick={limparFiltros} className="text-xs text-slate-500 hover:underline">
              Limpar todos
            </button>
          </div>
        )}
      </div>

      {erro && <div className="text-sm text-red-600 mb-2">{erro}</div>}

      <div className="border border-slate-200 bg-white rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-100 text-left">
            <tr>
              <th className="px-3 py-2">Número</th>
              <th className="px-3 py-2">Data</th>
              <th className="px-3 py-2">Cliente</th>
              <th className="px-3 py-2">Estado</th>
              <th className="px-3 py-2 text-right">Valor</th>
              <th className="px-3 py-2"></th>
            </tr>
          </thead>
          <tbody>
            {lista.map((d) => {
              const dataDoc = new Date(d.data_documento)
              const hoje = new Date()
              hoje.setHours(0, 0, 0, 0)
              const dataAntiga = dataDoc < hoje
              const podeEditar = d.estado === 'rascunho' && !dataAntiga

              return (
                <tr key={d.id} className="border-t border-slate-100 hover:bg-slate-50">
                  <td className="px-3 py-2">
                    {d.estado === 'rascunho' ? (
                      <em className="text-slate-500">Rascunho</em>
                    ) : (
                      <span className="font-medium text-slate-800">{d.numero_formatado}</span>
                    )}
                  </td>
                  <td className="px-3 py-2 text-slate-700">{d.data_documento}</td>
                  <td className="px-3 py-2 text-slate-700">{d.cliente_nome}</td>
                  <td className="px-3 py-2">{stateLabel(d.estado)}</td>
                  <td className="px-3 py-2 text-right font-medium text-slate-800">
                    {formatMoney(d.total)} MZN
                  </td>
                  <td className="px-3 py-2 text-right space-x-3 whitespace-nowrap">
                    {podeEditar && (
                      <Link
                        to={`/vendas/faturas/${d.id}`}
                        className="text-xs text-slate-700 hover:underline"
                      >
                        Editar
                      </Link>
                    )}
                    {(d.estado === 'finalizado' || d.estado === 'anulado') && (
                      <>
                        <Link
                          to={`/vendas/faturas/${d.id}`}
                          className="text-xs text-slate-700 hover:underline"
                        >
                          Ver
                        </Link>
                        <button
                          type="button"
                          onClick={() => verPdf(d.id)}
                          className="text-xs text-slate-700 hover:underline"
                        >
                          PDF
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              )
            })}
            {lista.length === 0 && (
              <tr>
                <td colSpan={6} className="px-3 py-8 text-center text-slate-500">
                  Sem faturas.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}