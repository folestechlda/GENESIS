import { FormEvent, useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import type { Artigo, Cliente, Documento, Serie, TipoDocumentoFiscal } from './types'
import { api, downloadPdf } from '@/lib/api'
import { useDialog } from '@/components/Dialog'

type LinhaForm = {
  artigo_id: string
  quantidade: string
  desconto_percentual: string
  preco_unitario: string
}

const LINHA_VAZIA: LinhaForm = {
  artigo_id: '',
  quantidade: '1',
  desconto_percentual: '0',
  preco_unitario: '',
}

function formatMoney(v: string | number): string {
  const n = Number(v)
  if (Number.isNaN(n)) return String(v)
  return n.toLocaleString('pt-MZ', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const TIPOS_DOC = [
  { val: 'FT', label: 'FT — Fatura' },
  { val: 'VD', label: 'VD — Venda a dinheiro' },
  { val: 'FS', label: 'FS — Fatura Simplificada' },
  { val: 'COT', label: 'COT — Cotação' },
  { val: 'PRO', label: 'PRO — Proforma' },
  { val: 'GR', label: 'GR — Guia de Remessa' },
] as const

const ESTADO_LABELS: Record<string, string> = {
  rascunho: 'Rascunho',
  finalizado: 'Finalizado',
  anulado: 'Anulado',
}

const ESTADO_CLASSES: Record<string, string> = {
  rascunho: 'bg-slate-100 text-slate-700',
  finalizado: 'bg-green-100 text-green-700',
  anulado: 'bg-red-100 text-red-700',
}

export function NovaFaturaPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const dialog = useDialog()

  const [tipo, setTipo] = useState<TipoDocumentoFiscal>('FT')
  const [serieId, setSerieId] = useState('')
  const [dataDoc, setDataDoc] = useState(() => new Date().toISOString().slice(0, 10))
  const [dataVenc, setDataVenc] = useState('')
  const [condPag, setCondPag] = useState('')
  const [clienteId, setClienteId] = useState('')
  const [descGlobal, setDescGlobal] = useState('0')
  const [obs, setObs] = useState('')
  const [linhas, setLinhas] = useState<LinhaForm[]>([{ ...LINHA_VAZIA }])

  const [precoIncluiIva, setPrecoIncluiIva] = useState(true)

  const [ordemServico, setOrdemServico] = useState('')
  const [ordemCompra, setOrdemCompra] = useState('')
  const [requisicao, setRequisicao] = useState('')
  const [docOrigemRef, setDocOrigemRef] = useState('')

  const [origemId, setOrigemId] = useState('')
  const [origensDisponiveis, setOrigensDisponiveis] = useState<Documento[]>([])

  const [doc, setDoc] = useState<Documento | null>(null)
  const [series, setSeries] = useState<Serie[]>([])
  const [clientes, setClientes] = useState<Cliente[]>([])
  const [artigos, setArtigos] = useState<Artigo[]>([])

  const [erro, setErro] = useState<string | null>(null)
  const [aGravar, setAGravar] = useState(false)

  useEffect(() => {
    ;(async () => {
      try {
        const [ss, cs, as] = await Promise.all([
          api<Serie[]>('/api/series'),
          api<Cliente[]>('/api/clientes?apenas_ativos=true'),
          api<Artigo[]>('/api/artigos?apenas_ativos=true'),
        ])
        setSeries(ss)
        setClientes(cs)
        setArtigos(as)
      } catch (e) {
        setErro(e instanceof Error ? e.message : 'Erro ao carregar dados')
      }
    })()
  }, [])

  useEffect(() => {
    ;(async () => {
      try {
        const origens = await api<Documento[]>('/api/documentos/origens-abertas')
        setOrigensDisponiveis(origens)
      } catch {
        setOrigensDisponiveis([])
      }
    })()
  }, [])

  useEffect(() => {
    if (!origemId || id) return
    let cancelado = false
    ;(async () => {
      try {
        const origem = await api<Documento>(`/api/documentos/${origemId}`)
        if (cancelado) return
        if (origem.cliente_id) setClienteId(String(origem.cliente_id))
        setLinhas(
          origem.linhas.map((l) => ({
            artigo_id: String(l.artigo_id || ''),
            quantidade: String(l.quantidade),
            desconto_percentual: String(l.desconto_percentual),
            preco_unitario: String(l.preco_unitario),
          })),
        )
        setObs((prev) =>
          prev || `Convertido de ${origem.tipo_documento} ${origem.numero_formatado}`,
        )
        if (origem.condicao_pagamento) setCondPag(origem.condicao_pagamento)
        if (origem.tipo_documento === 'PO') setOrdemCompra(origem.numero_formatado)
        else if (origem.tipo_documento === 'OS') setOrdemServico(origem.numero_formatado)
        else if (origem.tipo_documento === 'RQ') setRequisicao(origem.numero_formatado)
      } catch (e) {
        setErro(e instanceof Error ? e.message : 'Erro ao carregar origem')
      }
    })()
    return () => {
      cancelado = true
    }
  }, [origemId, id])

  useEffect(() => {
    if (id) {
      ;(async () => {
        try {
          const d = await api<Documento>(`/api/documentos/${id}`)
          setDoc(d)
          setTipo(d.tipo_documento)
          setSerieId(String(d.serie_id))
          setDataDoc(d.data_documento)
          setDataVenc(d.data_vencimento || '')
          setCondPag(d.condicao_pagamento || '')
          setClienteId(String(d.cliente_id))
          setDescGlobal(String(d.desconto_global_percentual || '0'))
          setObs(d.observacoes || '')
          setOrigemId(d.documento_origem_id ? String(d.documento_origem_id) : '')
          setOrdemServico(d.ordem_servico || '')
          setOrdemCompra(d.ordem_compra || '')
          setRequisicao(d.requisicao || '')
          setDocOrigemRef(d.doc_origem_ref || '')
          setLinhas(
            d.linhas.map((l) => ({
              artigo_id: String(l.artigo_id || ''),
              quantidade: String(l.quantidade),
              desconto_percentual: String(l.desconto_percentual),
              preco_unitario: String(l.preco_unitario),
            })),
          )
        } catch (e) {
          setErro(e instanceof Error ? e.message : 'Erro ao carregar documento')
        }
      })()
    }
  }, [id])

  const seriesFiltradas = useMemo(
    () => series.filter((s) => s.tipo_documento === tipo && s.ativo),
    [series, tipo],
  )

  const isNaoFiscal = ['COT', 'PRO', 'GR', 'PO', 'OS', 'RQ'].includes(tipo)
  const permiteOrigem = ['FT', 'VD', 'FS'].includes(tipo)
  const permiteReferencias = ['FT', 'VD', 'FS', 'NC', 'ND'].includes(tipo)

  function addLinha() {
    setLinhas((ls) => [...ls, { ...LINHA_VAZIA }])
  }
  function removeLinha(idx: number) {
    setLinhas((ls) => ls.filter((_, i) => i !== idx))
  }
  function updateLinha(idx: number, campo: keyof LinhaForm, valor: string) {
    setLinhas((ls) => {
      const copia = [...ls]
      copia[idx] = { ...copia[idx], [campo]: valor }
      if (campo === 'artigo_id' && valor) {
        const art = artigos.find((a) => a.id === Number(valor))
        if (art) copia[idx].preco_unitario = String(art.preco_unitario)
      }
      return copia
    })
  }

  const dataAntiga = doc?.data_documento && new Date(doc.data_documento) < new Date(new Date().setHours(0, 0, 0, 0))
  const readOnly = doc?.estado === 'finalizado' || doc?.estado === 'anulado' || !!dataAntiga

  const total = useMemo(() => {
    let sub = 0
    let totalIva = 0
    for (const l of linhas) {
      const p = Number(l.preco_unitario) || 0
      const q = Number(l.quantidade) || 0
      const d = Number(l.desconto_percentual) || 0
      const art = artigos.find((a) => a.id === Number(l.artigo_id))
      const taxa = art ? Number(artigos.find((a) => a.id === Number(l.artigo_id))?.imposto_id ? '0' : '0') : 0
      const totLinha = p * q * (1 - d / 100)
      sub += totLinha
      // IVA calculation would need imposto info
    }
    const desc = sub * (Number(descGlobal) / 100)
    return { subtotal: sub - desc, desconto: desc }
  }, [linhas, descGlobal, artigos])

  const origemLabel = useMemo(() => {
    if (!doc) return null
    if (doc.ordem_compra) return `P.O. ${doc.ordem_compra}`
    if (doc.ordem_servico) return `O.S. ${doc.ordem_servico}`
    if (doc.requisicao) return `RQ ${doc.requisicao}`
    return null
  }, [doc])

  const tituloPagina = doc
    ? doc.estado === 'rascunho'
      ? 'Editar rascunho'
      : doc.estado === 'finalizado'
      ? `${tipo} ${doc.numero_formatado}`
      : `${tipo} ${doc.numero_formatado} (anulada)`
    : 'Novo documento'

  async function guardar(e: FormEvent) {
    e.preventDefault()
    if (readOnly) return

    const ok = await dialog.confirm({
      title: 'Guardar rascunho?',
      message: 'O documento será guardado como rascunho e poderá ser editado mais tarde.',
      confirmText: 'Guardar',
      cancelText: 'Cancelar',
      variant: 'question',
    })
    if (!ok) return

    setErro(null)
    setAGravar(true)

    try {
      const payload = {
        tipo_documento: tipo,
        serie_id: Number(serieId),
        data_documento: dataDoc,
        data_vencimento: dataVenc || null,
        condicao_pagamento: condPag || null,
        cliente_id: Number(clienteId),
        desconto_global_percentual: descGlobal,
        observacoes: obs || null,
        documento_origem_id: permiteOrigem && origemId ? Number(origemId) : null,
        ordem_servico: ordemServico || null,
        ordem_compra: ordemCompra || null,
        requisicao: requisicao || null,
        doc_origem_ref: docOrigemRef || null,
        preco_inclui_iva: precoIncluiIva,
        linhas: linhas.map((l) => ({
          artigo_id: Number(l.artigo_id),
          quantidade: l.quantidade,
          desconto_percentual: l.desconto_percentual,
          preco_unitario: l.preco_unitario,
        })),
      }

      if (id) {
        await api(`/api/documentos/${id}`, { method: 'PATCH', body: JSON.stringify(payload) })
        navigate(`/vendas/faturas/${id}`)
      } else {
        const novo = await api<Documento>('/api/documentos', {
          method: 'POST',
          body: JSON.stringify(payload),
        })
        navigate(`/vendas/faturas/${novo.id}`)
      }
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao guardar')
    } finally {
      setAGravar(false)
    }
  }

  async function gerarPDF() {
    if (!doc) return
    try {
      setErro(null)
      await downloadPdf(`/api/documentos/${doc.id}/pdf`)
    } catch (e) {
      await dialog.alert({
        title: 'Erro ao gerar PDF',
        message: e instanceof Error ? e.message : 'Erro',
        variant: 'danger',
      })
    }
  }

  async function anular() {
    if (!doc) return
    const motivo = await dialog.prompt({
      title: 'Anular documento',
      message: `Indique o motivo da anulação de ${doc.numero_formatado} (mín. 3 caracteres):`,
      placeholder: 'Motivo da anulação',
      minLength: 3,
      confirmText: 'Anular',
      cancelText: 'Cancelar',
      variant: 'danger',
    })
    if (motivo === null) return
    setErro(null)
    try {
      const d = await api<Documento>(`/api/documentos/${doc.id}/anular`, {
        method: 'POST',
        body: JSON.stringify({ motivo_anulacao: motivo.trim() }),
      })
      setDoc(d)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro ao anular')
    }
  }

  async function finalizar() {
    if (!doc) return

    const ok = await dialog.confirm({
      title: 'Finalizar documento?',
      message: 'Esta ação é irreversível. A numeração fiscal será atribuída e o documento não poderá mais ser editado.',
      confirmText: 'Finalizar',
      cancelText: 'Cancelar',
      variant: 'warning',
    })
    if (!ok) return

    setErro(null)
    setAGravar(true)
    try {
      const d = await api<Documento>(`/api/documentos/${doc.id}/finalizar`, { method: 'POST' })
      setDoc(d)
      navigate(`/vendas/faturas`)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro ao finalizar')
    } finally {
      setAGravar(false)
    }
  }

  return (
    <form onSubmit={guardar} className="space-y-4 max-w-5xl">
      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <button onClick={() => navigate(-1)} type="button" className="text-sm text-slate-500 hover:text-slate-800">
            ← Voltar
          </button>
          <div>
            <h1 className="text-lg font-semibold text-slate-800">{tituloPagina}</h1>
            {doc && (
              <div className="flex items-center gap-2 mt-1">
                <span className={`px-2 py-0.5 rounded text-xs ${ESTADO_CLASSES[doc.estado] || 'bg-slate-100 text-slate-700'}`}>
                  {ESTADO_LABELS[doc.estado] || doc.estado}
                </span>
                {doc.numero_formatado && doc.estado !== 'rascunho' && (
                  <span className="text-sm text-slate-500">#{doc.numero_formatado}</span>
                )}
              </div>
            )}
          </div>
        </div>
        {!readOnly && doc && doc.estado === 'rascunho' && !dataAntiga && (
          <div className="flex items-center gap-2">
            <button type="button" onClick={gerarPDF} className="px-3 py-1.5 border border-slate-300 rounded text-sm text-slate-700 hover:bg-slate-50">
              PDF
            </button>
            <button type="button" onClick={anular} className="px-3 py-1.5 border border-red-300 rounded text-sm text-red-700 hover:bg-red-50">
              Anular
            </button>
          </div>
        )}
      </div>

      {erro && <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2">{erro}</div>}

      {isNaoFiscal && (
        <div className="text-sm font-bold text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2 text-center">
          ESTE DOCUMENTO NÃO SERVE DE FATURA
        </div>
      )}

      {origemLabel && (
        <div className="text-sm text-green-800 bg-green-50 border border-green-200 rounded px-3 py-2">
          Origem: <strong>{origemLabel}</strong>
        </div>
      )}

      {/* Dados do Documento */}
      <div className="bg-white border border-slate-200 border-t-4 border-t-slate-800 rounded-lg p-4">
        <h2 className="text-sm font-semibold text-slate-700 mb-3">Dados do Documento</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <label className="block">
            <span className="block text-sm font-medium mb-1">Tipo</span>
            <select value={tipo} onChange={(e) => { setTipo(e.target.value as any); setSerieId('') }} disabled={readOnly} className={inp}>
              {TIPOS_DOC.map((t) => (
                <option key={t.val} value={t.val}>{t.label}</option>
              ))}
            </select>
          </label>

          <label className="block">
            <span className="block text-sm font-medium mb-1">Série</span>
            <select value={serieId} onChange={(e) => setSerieId(e.target.value)} disabled={readOnly} required className={inp}>
              <option value="" className="italic text-slate-400">Selecione</option>
              {seriesFiltradas.map((s) => (
                <option key={s.id} value={s.id}>{s.prefixo} (últ. {s.ultimo_numero})</option>
              ))}
            </select>
          </label>

          <label className="block">
            <span className="block text-sm font-medium mb-1">Data</span>
            <input type="date" value={dataDoc} onChange={(e) => setDataDoc(e.target.value)} disabled={readOnly} required className={inp} />
          </label>

          <label className="block md:col-span-2">
            <span className="block text-sm font-medium mb-1">Cliente</span>
            <select value={clienteId} onChange={(e) => setClienteId(e.target.value)} disabled={readOnly} required className={inp}>
              <option value="" className="italic text-slate-400">Selecione</option>
              {clientes.map((c) => (
                <option key={c.id} value={c.id}>{c.nome} ({c.nuit})</option>
              ))}
            </select>
          </label>

          <label className="block">
            <span className="block text-sm font-medium mb-1">Vencimento</span>
            <input type="date" value={dataVenc} onChange={(e) => setDataVenc(e.target.value)} disabled={readOnly} className={inp} />
          </label>

          <label className="block">
            <span className="block text-sm font-medium mb-1">Cond. Pagamento</span>
            <input type="text" value={condPag} onChange={(e) => setCondPag(e.target.value)} disabled={readOnly} placeholder="Selecione ou escreva" className={inp} />
          </label>

          {permiteOrigem && !doc && (
            <label className="block md:col-span-3">
              <span className="block text-sm font-medium mb-1">
                Origem interna (P.O. / O.S. / R.Q. do sistema)
              </span>
              <select
                value={origemId}
                onChange={(e) => setOrigemId(e.target.value)}
                disabled={readOnly}
                className={inp}
              >
                <option value="" className="italic text-slate-400">(sem origem interna)</option>
                {origensDisponiveis.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.tipo_documento} {o.numero_formatado} — {o.cliente_nome} — {formatMoney(o.total)} MZN
                  </option>
                ))}
              </select>
              <span className="text-xs text-slate-500">
                Se escolher uma origem, os dados e as linhas são pré-preenchidos automaticamente.
              </span>
            </label>
          )}
        </div>
      </div>

      {/* Referências do Cliente */}
      {permiteReferencias && (
        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <h2 className="text-sm font-semibold text-slate-700 mb-3">Referências do Cliente</h2>
          <p className="text-xs text-slate-500 mb-3">
            Coloque aqui as referências que o cliente emitiu (ex: Ordem de Compra do cliente, Ordem de Serviço, Requisição). Estes dados aparecem no PDF.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <label className="block">
              <span className="block text-sm font-medium mb-1">O.S. (Ordem de Serviço)</span>
              <input
                type="text"
                value={ordemServico}
                onChange={(e) => setOrdemServico(e.target.value)}
                disabled={readOnly}
                placeholder="Ex: OS-2026-042"
                className={inp}
              />
            </label>
            <label className="block">
              <span className="block text-sm font-medium mb-1">P.O. (Ordem de Compra)</span>
              <input
                type="text"
                value={ordemCompra}
                onChange={(e) => setOrdemCompra(e.target.value)}
                disabled={readOnly}
                placeholder="Ex: PO-2026-123"
                className={inp}
              />
            </label>
            <label className="block">
              <span className="block text-sm font-medium mb-1">Requisição</span>
              <input
                type="text"
                value={requisicao}
                onChange={(e) => setRequisicao(e.target.value)}
                disabled={readOnly}
                placeholder="Ex: REQ-089"
                className={inp}
              />
            </label>
            <label className="block">
              <span className="block text-sm font-medium mb-1">Ref. Documento (livre)</span>
              <input
                type="text"
                value={docOrigemRef}
                onChange={(e) => setDocOrigemRef(e.target.value)}
                disabled={readOnly}
                placeholder="Ex: Ref. externa"
                className={inp}
              />
            </label>
          </div>
        </div>
      )}

      {/* Linhas do Documento */}
      <div className="bg-white border border-slate-200 rounded-lg p-4">
        <div className="flex justify-between items-center mb-3">
          <h2 className="text-sm font-semibold text-slate-700">Linhas do Documento</h2>
          <label className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={precoIncluiIva}
              onChange={(e) => setPrecoIncluiIva(e.target.checked)}
              disabled={readOnly}
              className="w-4 h-4"
            />
            Preços já incluem IVA
          </label>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left">
              <tr>
                <th className="px-3 py-2 border-b border-slate-200">Artigo</th>
                <th className="px-3 py-2 border-b border-slate-200">Descrição</th>
                <th className="px-3 py-2 border-b border-slate-200 w-20 text-center">Qtd.</th>
                <th className="px-3 py-2 border-b border-slate-200 w-28 text-right">Preço Unit.</th>
                <th className="px-3 py-2 border-b border-slate-200 w-20 text-center">Desc.%</th>
                <th className="px-3 py-2 border-b border-slate-200 w-32 text-right">IVA</th>
                <th className="px-3 py-2 border-b border-slate-200 w-32 text-right">Total</th>
                <th className="px-3 py-2 border-b border-slate-200"></th>
              </tr>
            </thead>
            <tbody>
              {linhas.map((l, idx) => {
                const art = artigos.find((a) => a.id === Number(l.artigo_id))
                const p = Number(l.preco_unitario) || 0
                const q = Number(l.quantidade) || 0
                const d = Number(l.desconto_percentual) || 0
                const totLinha = p * q * (1 - d / 100)
                const taxaIva = art ? 0 : 0 // Would need imposto lookup
                const ivaLinha = totLinha * (taxaIva / 100)
                return (
                  <tr key={idx} className="border-t border-slate-100">
                    <td className="px-3 py-1.5">
                      <select value={l.artigo_id} onChange={(e) => updateLinha(idx, 'artigo_id', e.target.value)} disabled={readOnly} required className={inp}>
                        <option value="" className="italic text-slate-400">—</option>
                        {artigos.map((a) => (
                          <option key={a.id} value={a.id}>{a.codigo} — {a.descricao}</option>
                        ))}
                      </select>
                    </td>
                    <td className="px-3 py-1.5 text-slate-600">{art?.descricao || ''}</td>
                    <td className="px-3 py-1.5 text-center">
                      <input type="number" step="0.01" min="0.01" value={l.quantidade} onChange={(e) => updateLinha(idx, 'quantidade', e.target.value)} disabled={readOnly} required className={`${inp} text-center w-20`} />
                    </td>
                    <td className="px-3 py-1.5 text-right">
                      <input type="number" step="0.01" value={l.preco_unitario} onChange={(e) => updateLinha(idx, 'preco_unitario', e.target.value)} disabled={readOnly} required className={`${inp} text-right w-28`} />
                    </td>
                    <td className="px-3 py-1.5 text-center">
                      <input type="number" step="0.01" value={l.desconto_percentual} onChange={(e) => updateLinha(idx, 'desconto_percentual', e.target.value)} disabled={readOnly} className={`${inp} text-center w-20`} />
                    </td>
                    <td className="px-3 py-1.5 text-right text-slate-500">{taxaIva.toFixed(2)}%</td>
                    <td className="px-3 py-1.5 text-right font-medium">{formatMoney(totLinha)}</td>
                    <td className="px-3 py-1.5 text-right">
                      {!readOnly && linhas.length > 1 && (
                        <button type="button" onClick={() => removeLinha(idx)} className="text-red-500 hover:underline">✕</button>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        {!readOnly && (
          <button type="button" onClick={addLinha} className="mt-2 text-sm text-blue-600 hover:underline flex items-center gap-1">
            <span>+</span> Adicionar linha
          </button>
        )}
      </div>

      {/* Totais e Ações */}
      <div className="flex flex-col lg:flex-row gap-4">
        {/* Totais - lado direito */}
        <div className="lg:w-72 flex-1 lg:flex-none">
          <div className="bg-white border border-slate-200 rounded-lg p-4">
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-slate-600">Subtotal</span>
                <span className="font-medium">{formatMoney(total.subtotal)} MZN</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-slate-600">Desconto Global ({descGlobal}%)</span>
                <span className="font-medium text-red-600">- {formatMoney(total.desconto)} MZN</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-slate-600">IVA</span>
                <span className="font-medium">0.00 MZN</span>
              </div>
              <div className="border-t border-slate-200 pt-2 mt-2"></div>
              <div className="flex justify-between text-lg font-bold text-slate-800">
                <span>Total</span>
                <span>{formatMoney(total.subtotal)} MZN</span>
              </div>
            </div>

            <label className="block mt-4">
              <span className="block text-sm font-medium mb-1">Desconto Global %</span>
              <input type="number" step="0.01" min="0" max="100" value={descGlobal} onChange={(e) => setDescGlobal(e.target.value)} disabled={readOnly} className={`${inp} text-right`} />
            </label>

            <label className="block mt-4">
              <span className="block text-sm font-medium mb-1">Observações</span>
              <textarea value={obs} onChange={(e) => setObs(e.target.value)} disabled={readOnly} rows={3} className={inp} />
            </label>
          </div>
        </div>

        {/* Ações - lado esquerdo */}
        {!readOnly && (
          <div className="lg:w-72 flex-1 lg:flex-none">
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-semibold text-slate-700">Ações</h3>
              <button type="submit" disabled={aGravar} className="w-full px-4 py-2 bg-slate-900 text-white rounded text-sm disabled:opacity-50 hover:bg-slate-800">
                {aGravar ? 'A guardar...' : 'Guardar Rascunho'}
              </button>
              {doc && doc.estado === 'rascunho' && !dataAntiga && (
                <button type="button" onClick={finalizar} disabled={aGravar} className="w-full px-4 py-2 bg-green-600 text-white rounded text-sm disabled:opacity-50 hover:bg-green-700">
                  Finalizar Documento
                </button>
              )}
              {doc && doc.estado === 'rascunho' && !dataAntiga && (
                <button type="button" onClick={anular} className="w-full px-4 py-2 border border-red-300 text-red-700 rounded text-sm hover:bg-red-50">
                  Anular Documento
                </button>
              )}
              {doc && doc.estado === 'finalizado' && (
                <button type="button" onClick={gerarPDF} className="w-full px-4 py-2 border border-slate-300 text-slate-700 rounded text-sm hover:bg-slate-50">
                  Imprimir PDF
                </button>
              )}
            </div>
          </div>
        )}
      </div>
    </form>
  )
}

const inp = 'w-full border border-slate-300 rounded px-2 py-1.5 text-sm'