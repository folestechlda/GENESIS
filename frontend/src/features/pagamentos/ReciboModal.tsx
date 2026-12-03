import { FormEvent, useEffect, useState } from 'react'
import { api } from '@/lib/api'

type Pagamento = {
  id: number
  valor: string
  data_pagamento: string
  recibo_id: number | null
}

type Serie = {
  id: number
  tipo_documento: string
  prefixo: string
  ativo: boolean
}

type Metodo = {
  id: number
  codigo: string
  nome: string
  ativo: boolean
}

type ContaBancaria = {
  id: number
  banco: string
  titular: string
  conta: string
  nib: string | null
  principal: boolean
}

type Saldo = {
  documento_id: number
  numero_formatado: string
  total: string
  valor_pago: string
  saldo: string
  estado_pagamento: string
}

const METODOS_COM_REFERENCIA = new Set(['MPESA', 'EMOLA', 'CHQ', 'TRF'])

export function ReciboModal({
  documentoId,
  clienteId,
  onClose,
  onGravado,
}: {
  documentoId: number
  clienteId: number
  onClose: () => void
  onGravado: () => void
}) {
  const [pagamentos, setPagamentos] = useState<Pagamento[]>([])
  const [series, setSeries] = useState<Serie[]>([])
  const [metodos, setMetodos] = useState<Metodo[]>([])
  const [saldo, setSaldo] = useState<Saldo | null>(null)
const [contasBancarias, setContasBancarias] = useState<ContaBancaria[]>([])

const [serieId, setSerieId] = useState('')
const [data, setData] = useState(() => new Date().toISOString().slice(0, 10))
const [obs, setObs] = useState('')

const [metodoId, setMetodoId] = useState('')
const [valorNovo, setValorNovo] = useState('')
const [dataNovo, setDataNovo] = useState(() => new Date().toISOString().slice(0, 10))
const [referenciaNovo, setReferenciaNovo] = useState('')
const [bancoOrigemNovo, setBancoOrigemNovo] = useState('')
const [bancoDestinoIdNovo, setBancoDestinoIdNovo] = useState('')

const [erro, setErro] = useState<string | null>(null)
const [aEnviar, setAEnviar] = useState(false)

useEffect(() => {
  ;(async () => {
    try {
      const [ps, ss, ms, s, contas] = await Promise.all([
        api<Pagamento[]>(`/api/pagamentos?documento_id=${documentoId}`),
        api<Serie[]>('/api/series'),
        api<Metodo[]>('/api/metodos-pagamento'),
        api<Saldo>(`/api/pagamentos/saldo/${documentoId}`).catch(() => null),
        api<ContaBancaria[]>('/api/empresa/contas').catch(() => []),
      ])
      setContasBancarias(contas.filter(c => c.principal !== false))
        const pendentes = ps.filter((p) => !p.recibo_id && Number(p.valor) > 0)
        setPagamentos(pendentes)
        setSeries(ss.filter((x) => x.tipo_documento === 'RC' && x.ativo))
        setMetodos(ms.filter((m) => m.ativo))
        setSaldo(s)
        if (pendentes.length === 0 && s && Number(s.saldo) > 0) {
          setValorNovo(Number(s.saldo).toFixed(2))
        }
      } catch (e) {
        setErro(e instanceof Error ? e.message : 'Erro')
      }
    })()
  }, [documentoId])

  async function criarPagamento(): Promise<number | null> {
    if (!metodoId || !valorNovo) {
      setErro('Escolha o método e o valor.')
      return null
    }
    const metodo = metodos.find((m) => m.id === Number(metodoId))
    const exigeRef = metodo && METODOS_COM_REFERENCIA.has(metodo.codigo.toUpperCase())
    if (exigeRef && !referenciaNovo.trim()) {
      setErro(`O método ${metodo?.nome} exige referência.`)
      return null
    }
    const p = await api<{ id: number }>('/api/pagamentos', {
      method: 'POST',
      body: JSON.stringify({
        documento_id: documentoId,
        metodo_pagamento_id: Number(metodoId),
        data_pagamento: dataNovo,
        valor: valorNovo,
        referencia: referenciaNovo.trim() || null,
        observacoes: null,
        banco_origem: bancoOrigemNovo.trim() || null,
        banco_destino_id: bancoDestinoIdNovo ? Number(bancoDestinoIdNovo) : null,
      }),
    })
    return p.id
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setAEnviar(true)
    try {
      let ids = pagamentos.map((p) => p.id)
      if (ids.length === 0) {
        const id = await criarPagamento()
        if (id === null) {
          setAEnviar(false)
          return
        }
        ids = [id]
      }
      const rc = await api<{ id: number }>('/api/recibos', {
        method: 'POST',
        body: JSON.stringify({
          serie_id: Number(serieId),
          data_documento: data,
          cliente_id: clienteId,
          pagamentos_ids: ids,
          observacoes: obs || null,
        }),
      })
      await api(`/api/documentos/${rc.id}/finalizar`, { method: 'POST' })
      onGravado()
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro')
    } finally {
      setAEnviar(false)
    }
  }

  const total = pagamentos.reduce((s, p) => s + Number(p.valor), 0)
  const metodoSel = metodos.find((m) => m.id === Number(metodoId))
  const exigeRef = metodoSel && METODOS_COM_REFERENCIA.has(metodoSel.codigo.toUpperCase())
  const temPendentes = pagamentos.length > 0

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
      <form
        onSubmit={onSubmit}
        className="bg-white p-6 rounded shadow w-full max-w-md space-y-3 max-h-[90vh] overflow-auto"
      >
        <h2 className="text-lg font-semibold">Emitir recibo</h2>

        {temPendentes && (
          <>
            <p className="text-xs text-slate-500">Pagamentos pendentes de recibo:</p>
            <div className="text-sm bg-slate-50 border border-slate-200 rounded p-2 space-y-1 max-h-32 overflow-auto">
              {pagamentos.map((p) => (
                <div key={p.id} className="flex justify-between">
                  <span>{p.data_pagamento}</span>
                  <span>{Number(p.valor).toFixed(2)} MZN</span>
                </div>
              ))}
              <div className="pt-1 mt-1 border-t border-slate-200 flex justify-between font-semibold">
                <span>Total</span>
                <span>{total.toFixed(2)} MZN</span>
              </div>
            </div>
          </>
        )}

        {!temPendentes && (
          <>
            <p className="text-xs text-slate-500">
              Esta fatura ainda não tem pagamentos. Registe um agora para emitir o recibo:
            </p>

            {saldo && (
              <div className="text-xs bg-slate-50 border border-slate-200 rounded p-2">
                <div className="flex justify-between">
                  <span>Total da fatura:</span>
                  <span>{Number(saldo.total).toFixed(2)} MZN</span>
                </div>
                <div className="flex justify-between">
                  <span>Já pago:</span>
                  <span>{Number(saldo.valor_pago).toFixed(2)} MZN</span>
                </div>
                <div className="flex justify-between font-semibold">
                  <span>Em dívida:</span>
                  <span>{Number(saldo.saldo).toFixed(2)} MZN</span>
                </div>
              </div>
            )}

            <label className="block">
              <span className="block text-sm font-medium mb-1">Método de pagamento *</span>
              <select
                className={inp}
                value={metodoId}
                onChange={(e) => setMetodoId(e.target.value)}
                required
              >
                <option value="" className="italic text-slate-400">Selecione</option>
                {metodos.map((m) => (
                  <option key={m.id} value={m.id}>{m.nome}</option>
                ))}
              </select>
            </label>

            <div className="grid grid-cols-2 gap-2">
              <label className="block">
                <span className="block text-sm font-medium mb-1">Valor (MZN) *</span>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  className={inp}
                  value={valorNovo}
                  onChange={(e) => setValorNovo(e.target.value)}
                  required
                />
              </label>
              <label className="block">
                <span className="block text-sm font-medium mb-1">Data *</span>
                <input
                  type="date"
                  className={inp}
                  value={dataNovo}
                  onChange={(e) => setDataNovo(e.target.value)}
                  required
                />
              </label>
            </div>

            {exigeRef && (
              <label className="block">
                <span className="block text-sm font-medium mb-1">Referência *</span>
                <input
                  type="text"
                  className={inp}
                  value={referenciaNovo}
                  onChange={(e) => setReferenciaNovo(e.target.value)}
                  placeholder="Ex: código M-Pesa"
                  required
                />
              </label>
            )}

            {/* Dados bancários para transferência/cheque */}
            {metodoSel && (['TRF', 'CHQ'].includes(metodoSel.codigo.toUpperCase())) && (
              <>
                <label className="block">
                  <span className="block text-sm font-medium mb-1">Banco de origem *</span>
                  <input
                    type="text"
                    className={inp}
                    value={bancoOrigemNovo}
                    onChange={(e) => setBancoOrigemNovo(e.target.value)}
                    placeholder="Ex: Banco do cliente"
                    required
                  />
                </label>
                <label className="block">
                  <span className="block text-sm font-medium mb-1">Conta beneficiária (startup) *</span>
                  <select
                    className={inp}
                    value={bancoDestinoIdNovo}
                    onChange={(e) => setBancoDestinoIdNovo(e.target.value)}
                    required
                  >
                    <option value="" className="italic text-slate-400">Selecione a conta</option>
                    {contasBancarias.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.banco} - {c.titular} - {c.conta}{c.nib ? ` (NIB: ${c.nib})` : ''}{c.principal ? ' ★' : ''}
                      </option>
                    ))}
                  </select>
                </label>
              </>
            )}
          </>
        )}

        <hr className="border-slate-200" />

        <label className="block">
          <span className="block text-sm font-medium mb-1">Série RC *</span>
          <select
            className={inp}
            value={serieId}
            onChange={(e) => setSerieId(e.target.value)}
            required
          >
            <option value="" className="italic text-slate-400">Selecione</option>
            {series.map((s) => (
              <option key={s.id} value={s.id}>{s.prefixo}</option>
            ))}
          </select>
        </label>

        <label className="block">
          <span className="block text-sm font-medium mb-1">Data do recibo *</span>
          <input
            type="date"
            className={inp}
            value={data}
            onChange={(e) => setData(e.target.value)}
            required
          />
        </label>

        <label className="block">
          <span className="block text-sm font-medium mb-1">Observações</span>
          <textarea
            className={inp}
            rows={2}
            value={obs}
            onChange={(e) => setObs(e.target.value)}
          />
        </label>

        {erro && <div className="text-sm text-red-600">{erro}</div>}

        <div className="flex justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={onClose}
            className="px-3 py-1.5 text-sm text-slate-600"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={aEnviar || !serieId || (!temPendentes && (!metodoId || !valorNovo))}
            className="px-3 py-1.5 bg-slate-900 text-white rounded text-sm disabled:opacity-50"
          >
            {aEnviar ? 'A emitir…' : 'Emitir recibo'}
          </button>
        </div>
      </form>
    </div>
  )
}

const inp = 'w-full border border-slate-300 rounded px-3 py-2 text-sm'