import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '@/lib/api'
import { ReciboModal } from '@/features/pagamentos/ReciboModal'

type FaturaPendente = {
  documento_id: number
  numero_formatado: string
  cliente_id: number | null
  cliente_nome: string
  cliente_nuit: string
  total_documento: string
  total_pendente: string
  n_pagamentos: number
}

function formatMoney(v: string | number) {
  const n = Number(v)
  if (Number.isNaN(n)) return String(v)
  return n.toLocaleString('pt-MZ', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
}

export function NovoReciboPage() {
  const navigate = useNavigate()
  const [faturas, setFaturas] = useState<FaturaPendente[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [selecionada, setSelecionada] = useState<FaturaPendente | null>(null)
  const [carregado, setCarregado] = useState(false)

  async function carregar() {
    try {
      const dados = await api<FaturaPendente[]>('/api/recibos/faturas-pendentes')
      setFaturas(Array.isArray(dados) ? dados : [])
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro ao carregar')
    } finally {
      setCarregado(true)
    }
  }

  useEffect(() => {
    carregar()
  }, [])

  return (
    <div className="space-y-4 max-w-4xl">
      <div className="flex items-center gap-4">
        <button
          onClick={() => navigate('/vendas/recibos')}
          type="button"
          className="text-sm text-slate-500 hover:text-slate-800"
        >
          ← Voltar
        </button>
        <h1 className="text-lg font-semibold text-slate-800">Emitir Recibo</h1>
      </div>

      <div className="text-sm text-slate-600 bg-slate-50 border border-slate-200 rounded px-3 py-2">
        Escolha uma fatura para emitir o recibo dos pagamentos pendentes.
      </div>

      {erro && (
        <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2">
          {erro}
        </div>
      )}

      {!carregado && <div className="text-sm text-slate-500">A carregar…</div>}

      {carregado && faturas.length === 0 && (
        <div className="text-sm text-slate-500 bg-white border border-slate-200 rounded px-3 py-6 text-center">
          Não há faturas com pagamentos pendentes de recibo.
        </div>
      )}

      {faturas.length > 0 && (
        <div className="bg-white border border-slate-200 rounded overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-100 text-left">
              <tr>
                <th className="px-3 py-2">Fatura</th>
                <th className="px-3 py-2">Cliente</th>
                <th className="px-3 py-2 text-right">Total fatura</th>
                <th className="px-3 py-2 text-right">Pendente de recibo</th>
                <th className="px-3 py-2 text-center">Pagamentos</th>
                <th className="px-3 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {faturas.map((f) => (
                <tr key={f.documento_id} className="border-t border-slate-100">
                  <td className="px-3 py-2 font-medium">{f.numero_formatado}</td>
                  <td className="px-3 py-2">
                    {f.cliente_nome}
                    {f.cliente_nuit && (
                      <div className="text-xs text-slate-500">NUIT {f.cliente_nuit}</div>
                    )}
                  </td>
                  <td className="px-3 py-2 text-right">
                    {formatMoney(f.total_documento)} MZN
                  </td>
                  <td className="px-3 py-2 text-right font-medium text-amber-700">
                    {formatMoney(f.total_pendente)} MZN
                  </td>
                  <td className="px-3 py-2 text-center">{f.n_pagamentos}</td>
                  <td className="px-3 py-2 text-right">
                    <button
                      type="button"
                      onClick={() => setSelecionada(f)}
                      className="text-xs text-blue-600 hover:underline font-medium"
                    >
                      Emitir recibo
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {selecionada && selecionada.cliente_id !== null && (
        <ReciboModal
          documentoId={selecionada.documento_id}
          clienteId={selecionada.cliente_id}
          onClose={() => setSelecionada(null)}
          onGravado={async () => {
            setSelecionada(null)
            await carregar()
          }}
        />
      )}
    </div>
  )
}