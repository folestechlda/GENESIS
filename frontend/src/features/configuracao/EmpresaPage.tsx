import { FormEvent, ReactNode, useEffect, useRef, useState } from 'react'
import { api, getToken, getEmitenteAtivoId } from '@/lib/api'
import { Empresa, RegimeIVA } from './types'
import { useDialog } from '@/components/Dialog'

const REGIMES: { valor: RegimeIVA; label: string }[] = [
  { valor: 'geral', label: 'Geral' },
  { valor: 'simplificado', label: 'Simplificado' },
  { valor: 'isento', label: 'Isento' },
]

type FormState = {
  nuit: string
  designacao: string
  morada: string
  telefone: string
  email: string
  atividade: string
  regime_iva: RegimeIVA
}

const VAZIO: FormState = {
  nuit: '',
  designacao: '',
  morada: '',
  telefone: '',
  email: '',
  atividade: '',
  regime_iva: 'geral',
}

function _emitenteHeaders(): Record<string, string> {
  const headers: Record<string, string> = {}
  const token = getToken()
  if (token) headers['Authorization'] = `Bearer ${token}`
  const eid = getEmitenteAtivoId()
  if (eid) headers['X-Emitente-ID'] = String(eid)
  return headers
}

export function EmpresaPage() {
  const [form, setForm] = useState<FormState>(VAZIO)
  const [carregado, setCarregado] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)
  const [aGuardar, setAGuardar] = useState(false)

  const [logoErro, setLogoErro] = useState<string | null>(null)
  const [logoOk, setLogoOk] = useState<string | null>(null)
  const [aEnviarLogo, setAEnviarLogo] = useState(false)
  const [logoUrl, setLogoUrl] = useState<string | null>(null)
  const [logoVersion, setLogoVersion] = useState(0)
  const fileRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    ;(async () => {
      try {
        const data = await api<Empresa | null>('/api/empresa')
        if (data) {
          setForm({
            nuit: data.nuit,
            designacao: data.designacao,
            morada: data.morada,
            telefone: data.telefone ?? '',
            email: data.email ?? '',
            atividade: data.atividade ?? '',
            regime_iva: data.regime_iva,
          })
        }
      } catch (e) {
        setErro(e instanceof Error ? e.message : 'Erro')
      } finally {
        setCarregado(true)
      }
    })()
  }, [])

  useEffect(() => {
    let cancelado = false
    let objectUrl: string | null = null
    ;(async () => {
      try {
        const res = await fetch('/api/empresa/logotipo', {
          headers: _emitenteHeaders(),
        })
        if (!res.ok) {
          if (!cancelado) setLogoUrl(null)
          return
        }
        const blob = await res.blob()
        objectUrl = URL.createObjectURL(blob)
        if (!cancelado) {
          setLogoUrl((prev) => {
            if (prev) URL.revokeObjectURL(prev)
            return objectUrl
          })
        } else {
          URL.revokeObjectURL(objectUrl)
        }
      } catch {
        if (!cancelado) setLogoUrl(null)
      }
    })()
    return () => {
      cancelado = true
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [logoVersion])

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setOk(null)
    setAGuardar(true)
    try {
      await api('/api/empresa', {
        method: 'PUT',
        body: JSON.stringify({
          ...form,
          telefone: form.telefone || null,
          email: form.email || null,
          atividade: form.atividade || null,
        }),
      })
      setOk('Dados do emitente guardados.')
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro')
    } finally {
      setAGuardar(false)
    }
  }

  async function enviarLogotipo(e: FormEvent) {
    e.preventDefault()
    setLogoErro(null)
    setLogoOk(null)
    const f = fileRef.current?.files?.[0]
    if (!f) {
      setLogoErro('Escolha um ficheiro.')
      return
    }
    const fd = new FormData()
    fd.append('file', f)
    setAEnviarLogo(true)
    try {
      const res = await fetch('/api/empresa/logotipo', {
        method: 'POST',
        headers: _emitenteHeaders(),
        body: fd,
      })
      if (!res.ok) {
        const txt = await res.text()
        let msg = txt || 'Falha no upload'
        try {
          const j = JSON.parse(txt)
          if (j.detail) msg = j.detail
        } catch {
          /* ignorar */
        }
        throw new Error(msg)
      }
      setLogoOk('Logotipo atualizado.')
      setLogoVersion((v) => v + 1)
      if (fileRef.current) fileRef.current.value = ''
    } catch (err) {
      setLogoErro(err instanceof Error ? err.message : 'Erro')
    } finally {
      setAEnviarLogo(false)
    }
  }

  if (!carregado) return <div className="text-sm text-slate-500">A carregar…</div>

  return (
    <div className="max-w-3xl space-y-6">
      <form onSubmit={onSubmit} className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <Campo label="NUIT" obrigatorio>
            <input
              className={inp}
              value={form.nuit}
              onChange={(e) => setForm({ ...form, nuit: e.target.value })}
              required
            />
          </Campo>
          <Campo label="Regime de IVA" obrigatorio>
            <select
              className={inp}
              value={form.regime_iva}
              onChange={(e) =>
                setForm({ ...form, regime_iva: e.target.value as RegimeIVA })
              }
            >
              {REGIMES.map((r) => (
                <option key={r.valor} value={r.valor}>
                  {r.label}
                </option>
              ))}
            </select>
          </Campo>
        </div>

        <Campo label="Designação" obrigatorio>
          <input
            className={inp}
            value={form.designacao}
            onChange={(e) => setForm({ ...form, designacao: e.target.value })}
            required
          />
        </Campo>

        <Campo label="Morada" obrigatorio>
          <input
            className={inp}
            value={form.morada}
            onChange={(e) => setForm({ ...form, morada: e.target.value })}
            required
          />
        </Campo>

        <div className="grid grid-cols-2 gap-4">
          <Campo label="Telefone">
            <input
              className={inp}
              value={form.telefone}
              onChange={(e) => setForm({ ...form, telefone: e.target.value })}
            />
          </Campo>
          <Campo label="Email">
            <input
              type="email"
              className={inp}
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
          </Campo>
        </div>

        <Campo label="Atividade">
          <input
            className={inp}
            value={form.atividade}
            onChange={(e) => setForm({ ...form, atividade: e.target.value })}
          />
        </Campo>

        {erro && <div className="text-sm text-red-600">{erro}</div>}
        {ok && <div className="text-sm text-green-700">{ok}</div>}

        <button
          type="submit"
          disabled={aGuardar}
          className="px-4 py-2 bg-slate-900 text-white rounded text-sm hover:bg-slate-800 disabled:opacity-50"
        >
          {aGuardar ? 'A guardar…' : 'Guardar'}
        </button>
      </form>

      <div className="border-t border-slate-200 pt-6">
        <h2 className="text-base font-semibold mb-3">Contas bancárias</h2>
        <ContasBancariasSection />
      </div>

      <div className="border-t border-slate-200 pt-6">
        <h2 className="text-base font-semibold mb-3">Logótipo</h2>

        <div className="mb-3">
          {logoUrl ? (
            <img
              src={logoUrl}
              alt="Logótipo"
              className="max-h-24 border border-slate-200 rounded bg-white p-1"
            />
          ) : (
            <p className="text-xs text-slate-400 italic">
              (sem logótipo carregado)
            </p>
          )}
        </div>

        <form onSubmit={enviarLogotipo} className="flex items-center gap-3">
          <input
            ref={fileRef}
            type="file"
            accept=".png,.jpg,.jpeg,.svg,image/png,image/jpeg,image/svg+xml"
            className="text-sm"
          />
          <button
            type="submit"
            disabled={aEnviarLogo}
            className="px-3 py-1.5 bg-slate-700 text-white rounded text-sm hover:bg-slate-600 disabled:opacity-50"
          >
            {aEnviarLogo ? 'A enviar…' : 'Enviar'}
          </button>
        </form>
        <p className="text-xs text-slate-500 mt-2">
          PNG, JPG ou SVG, até 2 MB. Se ainda não guardaste os dados do emitente, guarda primeiro.
        </p>

        {logoErro && <div className="text-sm text-red-600 mt-2">{logoErro}</div>}
        {logoOk && <div className="text-sm text-green-700 mt-2">{logoOk}</div>}
      </div>
    </div>
  )
}

const inp = 'w-full border border-slate-300 rounded px-3 py-2 text-sm'

function Campo({
  label,
  children,
  obrigatorio,
}: {
  label: string
  children: ReactNode
  obrigatorio?: boolean
}) {
  return (
    <label className="block">
      <span className="block text-sm font-medium mb-1">
        {label} {obrigatorio && <span className="text-red-600">*</span>}
      </span>
      {children}
    </label>
  )
}

// =====================================================================
// Contas Bancárias
// =====================================================================

type ContaBancaria = {
  id: number
  empresa_id: number
  banco: string
  titular: string
  conta: string
  nib: string | null
  swift: string | null
  principal: boolean
  ativo: boolean
  criado_em: string
}

function ContasBancariasSection() {
  const dialog = useDialog()
  const [contas, setContas] = useState<ContaBancaria[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [aAbrir, setAAbrir] = useState(false)
  const [editar, setEditar] = useState<ContaBancaria | null>(null)

  async function carregar() {
    try {
      const dados = await api<ContaBancaria[]>('/api/empresa/contas')
      setContas(dados)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro')
    }
  }

  useEffect(() => { carregar() }, [])

  async function eliminar(id: number) {
    const ok = await dialog.confirm({
      title: 'Eliminar conta?',
      message: 'Esta conta deixará de aparecer nas faturas e recibos.',
      confirmText: 'Eliminar',
      variant: 'danger',
    })
    if (!ok) return
    try {
      await api(`/api/empresa/contas/${id}`, { method: 'DELETE' })
      await carregar()
    } catch (e) {
      await dialog.alert({ title: 'Erro', message: e instanceof Error ? e.message : 'Erro', variant: 'danger' })
    }
  }


  return (
    <div className="space-y-3">
      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => { setEditar(null); setAAbrir(true) }}
          className="px-3 py-1.5 bg-slate-900 text-white rounded text-sm"
        >
          + Adicionar conta
        </button>
      </div>

      {erro && <div className="text-sm text-red-600">{erro}</div>}

      {contas.length === 0 && (
        <p className="text-sm text-slate-500 italic">
          Ainda não há contas bancárias configuradas. Estas aparecem no rodapé das faturas e dos recibos.
        </p>
      )}

      {contas.length > 0 && (
        <div className="bg-white border border-slate-200 rounded overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-100 text-left">
              <tr>
                <th className="px-3 py-2">Banco</th>
                <th className="px-3 py-2">Titular</th>
                <th className="px-3 py-2">Conta</th>
                <th className="px-3 py-2">NIB</th>
                <th className="px-3 py-2">SWIFT</th>
                <th className="px-3 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {contas.map((c) => (
                <tr key={c.id} className="border-t border-slate-100">
                  <td className="px-3 py-2 font-medium">
                    {c.banco}
                    {c.principal && <span className="ml-2 text-amber-600">★</span>}
                  </td>
                  <td className="px-3 py-2">{c.titular}</td>
                  <td className="px-3 py-2 font-mono text-xs">{c.conta}</td>
                  <td className="px-3 py-2 font-mono text-xs">{c.nib || '—'}</td>
                  <td className="px-3 py-2 font-mono text-xs">{c.swift || '—'}</td>
                  <td className="px-3 py-2 text-right space-x-2 whitespace-nowrap">
                    <button onClick={() => { setEditar(c); setAAbrir(true) }} className="text-xs text-blue-600 hover:underline">
                      Editar
                    </button>
                    <button onClick={() => eliminar(c.id)} className="text-xs text-red-600 hover:underline">
                      Eliminar
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {aAbrir && (
        <ContaBancariaForm
          inicial={editar}
          onClose={() => setAAbrir(false)}
          onGravado={async () => {
            setAAbrir(false)
            await carregar()
          }}
        />
      )}
    </div>
  )
}

function ContaBancariaForm({
  inicial, onClose, onGravado,
}: {
  inicial: ContaBancaria | null
  onClose: () => void
  onGravado: () => void
}) {
  const [banco, setBanco] = useState(inicial?.banco ?? '')
  const [titular, setTitular] = useState(inicial?.titular ?? '')
  const [conta, setConta] = useState(inicial?.conta ?? '')
  const [nib, setNib] = useState(inicial?.nib ?? '')
  const [swift, setSwift] = useState(inicial?.swift ?? '')
  const [principal, setPrincipal] = useState(inicial?.principal ?? false)
  const [ativo, setAtivo] = useState(inicial?.ativo ?? true)
  const [erro, setErro] = useState<string | null>(null)
  const [aEnviar, setAEnviar] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setAEnviar(true)
    try {
      const body = {
        banco,
        titular,
        conta,
        nib: nib || null,
        swift: swift || null,
        principal,
        ativo,
      }
      if (inicial) {
        await api(`/api/empresa/contas/${inicial.id}`, {
          method: 'PATCH',
          body: JSON.stringify(body),
        })
      } else {
        await api('/api/empresa/contas', {
          method: 'POST',
          body: JSON.stringify(body),
        })
      }
      onGravado()
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro')
    } finally {
      setAEnviar(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
      <form onSubmit={onSubmit} className="bg-white p-6 rounded shadow w-full max-w-lg space-y-3">
        <h3 className="text-lg font-semibold">{inicial ? 'Editar conta' : 'Nova conta bancária'}</h3>

        <Campo label="Banco *" obrigatorio>
          <input className={inp} value={banco} onChange={(e) => setBanco(e.target.value)} required />
        </Campo>

        <Campo label="Titular (nome do emitente) *" obrigatorio>
          <input className={inp} value={titular} onChange={(e) => setTitular(e.target.value)} required />
        </Campo>

        <Campo label="Número da conta *" obrigatorio>
          <input className={inp} value={conta} onChange={(e) => setConta(e.target.value)} required />
        </Campo>

        <div className="grid grid-cols-2 gap-3">
          <Campo label="NIB">
            <input className={inp} value={nib} onChange={(e) => setNib(e.target.value)} maxLength={30} />
          </Campo>
          <Campo label="SWIFT / BIC">
            <input
              className={inp}
              value={swift}
              onChange={(e) => setSwift(e.target.value.toUpperCase())}
              maxLength={11}
            />
          </Campo>
        </div>

        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={principal} onChange={(e) => setPrincipal(e.target.checked)} />
          Conta principal (aparece com ★ no PDF)
        </label>

        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={ativo} onChange={(e) => setAtivo(e.target.checked)} />
          Ativa
        </label>

        {erro && <div className="text-sm text-red-600">{erro}</div>}

        <div className="flex justify-end gap-2 pt-2">
          <button type="button" onClick={onClose} className="px-3 py-1.5 text-sm text-slate-600">
            Cancelar
          </button>
          <button
            type="submit"
            disabled={aEnviar}
            className="px-3 py-1.5 bg-slate-900 text-white rounded text-sm disabled:opacity-50"
          >
            {aEnviar ? 'A guardar…' : 'Guardar'}
          </button>
        </div>
      </form>
    </div>
  )
}