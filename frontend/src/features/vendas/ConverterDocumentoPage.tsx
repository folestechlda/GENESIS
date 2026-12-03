import { FormEvent, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '@/lib/api'
import type { Documento, Serie } from './types'
import { useDialog } from '@/components/Dialog'

type TipoDestino = 'FT' | 'VD' | 'FS'

const TIPOS_DESTINO: { val: TipoDestino; label: string }[] = [
  { val: 'FT', label: 'FT — Fatura' },
  { val: 'VD', label: 'VD — Venda a dinheiro' },
  { val: 'FS', label: 'FS — Fatura Simplificada' },
]

export function ConverterDocumentoPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const dialog = useDialog()

  const [doc, setDoc] = useState<Documento | null>(null)
  const [series, setSeries] = useState<Serie[]>([])
  const [tipoDestino, setTipoDestino] = useState<TipoDestino>('FT')
  const [serieId, setSerieId] = useState('')
  const [dataDoc, setDataDoc] = useState(() => new Date().toISOString().slice(0, 10))

  const [erro, setErro] = useState<string | null>(null)
  const [aConverter, setAConverter] = useState(false)

  useEffect(() => {
    ;(async () => {
      try {
        const [d, ss] = await Promise.all([
          api<Documento>(`/api/documentos/${id}`),
          api<Serie[]>('/api/series'),
        ])
        setDoc(d)
        setSeries(ss)
      } catch (e) {
        setErro(e instanceof Error ? e.message : 'Erro')
      }
    })()
  }, [id])

  const dataAntiga = doc?.data_documento ? new Date(doc.data_documento) < new Date(new Date().setHours(0, 0, 0, 0)) : false
  const readOnly = !!dataAntiga

  const seriesFiltradas = series.filter((s) => s.tipo_documento === tipoDestino && s.ativo)

  async function converter(e: FormEvent) {
    e.preventDefault()
    if (!doc) return

    const ok = await dialog.confirm({
      title: 'Converter documento?',
      message: `O documento ${doc.numero_formatado} será convertido numa fatura em rascunho.`,
      confirmText: 'Converter',
      variant: 'question',
    })
    if (!ok) return

    setErro(null)
    setAConverter(true)
    try {
      const novo = await api<Documento>(`/api/documentos/${doc.id}/converter`, {
        method: 'POST',
        body: JSON.stringify({
          tipo_destino: tipoDestino,
          serie_id: Number(serieId),
          data_documento: dataDoc,
        }),
      })
      navigate(`/vendas/faturas/${novo.id}`)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro ao converter')
    } finally {
      setAConverter(false)
    }
  }

  if (!doc) {
    return <div className="text-sm text-slate-500">A carregar documento…</div>
  }

  return (
    <form onSubmit={converter} className="space-y-4 max-w-3xl">
      <div className="flex items-center gap-4">
        <button type="button" onClick={() => navigate(-1)} className="text-sm text-slate-500 hover:text-slate-800">
          ← Voltar
        </button>
        <h1 className="text-lg font-semibold text-slate-800">
          Converter {doc.numero_formatado}
        </h1>
      </div>

      {erro && (
        <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2">
          {erro}
        </div>
      )}

      <div className="bg-slate-50 border border-slate-200 rounded p-3 text-sm">
        <div className="grid grid-cols-2 gap-2">
          <div><span className="text-slate-500">Cliente:</span> {doc.cliente_nome}</div>
          <div><span className="text-slate-500">NUIT:</span> {doc.cliente_nuit}</div>
          <div><span className="text-slate-500">Total origem:</span> {Number(doc.total).toFixed(2)} MZN</div>
          <div><span className="text-slate-500">Linhas:</span> {doc.linhas.length}</div>
        </div>
      </div>

      {doc.documento_destino_id && (
        <div className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded px-3 py-2">
          Este documento já foi convertido (destino #{doc.documento_destino_id}).
        </div>
      )}

      <div className="bg-white border border-slate-200 p-4 grid grid-cols-1 md:grid-cols-3 gap-3">
        <label className="block">
          <span className="block text-sm font-medium mb-1">Tipo destino</span>
          <select
            value={tipoDestino}
            onChange={(e) => { setTipoDestino(e.target.value as TipoDestino); setSerieId('') }}
            className={inp}
            disabled={readOnly}
          >
            {TIPOS_DESTINO.map((t) => (
              <option key={t.val} value={t.val}>{t.label}</option>
            ))}
          </select>
        </label>

        <label className="block">
          <span className="block text-sm font-medium mb-1">Série destino</span>
          <select value={serieId} onChange={(e) => setSerieId(e.target.value)} required className={inp} disabled={readOnly}>
            <option value="" className="italic text-slate-400">Selecione</option>
            {seriesFiltradas.map((s) => (
              <option key={s.id} value={s.id}>{s.prefixo} (últ. {s.ultimo_numero})</option>
            ))}
          </select>
        </label>

        <label className="block">
          <span className="block text-sm font-medium mb-1">Data</span>
          <input type="date" value={dataDoc} onChange={(e) => setDataDoc(e.target.value)} required className={inp} disabled={readOnly} />
        </label>
      </div>

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={aConverter || !!doc.documento_destino_id || readOnly}
          className="px-4 py-2 bg-slate-900 text-white rounded text-sm disabled:opacity-50"
        >
          {aConverter ? 'A converter…' : 'Converter em rascunho'}
        </button>
      </div>
    </form>
  )
}

const inp = 'w-full border border-slate-300 rounded px-2 py-1 text-sm'