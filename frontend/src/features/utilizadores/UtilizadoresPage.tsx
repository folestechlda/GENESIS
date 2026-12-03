import { FormEvent, useEffect, useState } from 'react'
import { api } from '@/lib/api'
import type { EmitenteLite } from '@/lib/api'

type Perfil = 'administrador' | 'faturacao' | 'contabilista' | 'auditor'

type Utilizador = {
  id: number
  username: string
  nome_completo: string
  perfil: Perfil
  ativo: boolean
  criado_em: string
  emitentes_ids: number[]
}

const PERFIS: { valor: Perfil; label: string }[] = [
  { valor: 'administrador', label: 'Administrador' },
  { valor: 'faturacao', label: 'Faturação' },
  { valor: 'contabilista', label: 'Contabilista' },
  { valor: 'auditor', label: 'Auditor' },
]

const inp =
  'w-full border border-slate-300 rounded px-3 py-2 text-sm disabled:bg-slate-100'

export function UtilizadoresPage() {
  const [lista, setLista] = useState<Utilizador[]>([])
  const [emitentes, setEmitentes] = useState<EmitenteLite[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [aberto, setAberto] = useState(false)
  const [editar, setEditar] = useState<Utilizador | null>(null)

  async function carregar() {
    try {
      const [users, ems] = await Promise.all([
        api<Utilizador[]>('/api/utilizadores'),
        api<EmitenteLite[]>('/api/emitentes?apenas_ativos=true'),
      ])
      setLista(users)
      setEmitentes(ems)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro')
    }
  }

  useEffect(() => {
    carregar()
  }, [])

  async function alternarAtivo(u: Utilizador) {
    try {
      await api(`/api/utilizadores/${u.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ ativo: !u.ativo }),
      })
      await carregar()
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro')
    }
  }

  function emitentesLabel(u: Utilizador): string {
    if (u.perfil === 'administrador') return 'Todos (admin)'
    if (!u.emitentes_ids.length) return '—'
    const nomes = u.emitentes_ids
      .map((id) => emitentes.find((e) => e.id === id)?.nome)
      .filter(Boolean) as string[]
    return nomes.length ? nomes.join(', ') : `${u.emitentes_ids.length} emitente(s)`
  }

  return (
    <div className="space-y-4 max-w-5xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold text-slate-800">Utilizadores</h1>
          <p className="text-sm text-slate-500">
            Cada utilizador não-admin só acede aos emitentes atribuídos.
          </p>
        </div>
        <button
          onClick={() => {
            setEditar(null)
            setAberto(true)
          }}
          className="px-3 py-1.5 bg-slate-900 text-white rounded text-sm"
        >
          Novo utilizador
        </button>
      </div>

      {erro && <div className="text-sm text-red-600">{erro}</div>}

      <div className="bg-white border border-slate-200 rounded overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-100 text-left">
            <tr>
              <th className="px-3 py-2">Username</th>
              <th className="px-3 py-2">Nome</th>
              <th className="px-3 py-2">Perfil</th>
              <th className="px-3 py-2">Emitentes</th>
              <th className="px-3 py-2">Estado</th>
              <th className="px-3 py-2"></th>
            </tr>
          </thead>
          <tbody>
            {lista.map((u) => (
              <tr key={u.id} className="border-t border-slate-100">
                <td className="px-3 py-2 font-mono text-xs">{u.username}</td>
                <td className="px-3 py-2">{u.nome_completo}</td>
                <td className="px-3 py-2">{u.perfil}</td>
                <td className="px-3 py-2 text-slate-600">{emitentesLabel(u)}</td>
                <td className="px-3 py-2">
                  {u.ativo ? (
                    <span className="text-green-700">Ativo</span>
                  ) : (
                    <span className="text-red-700">Inativo</span>
                  )}
                </td>
                <td className="px-3 py-2 text-right space-x-3 whitespace-nowrap">
                  <button
                    onClick={() => {
                      setEditar(u)
                      setAberto(true)
                    }}
                    className="text-xs text-blue-600 hover:underline"
                  >
                    Editar
                  </button>
                  <button
                    onClick={() => alternarAtivo(u)}
                    className="text-xs text-amber-700 hover:underline"
                  >
                    {u.ativo ? 'Inativar' : 'Reativar'}
                  </button>
                </td>
              </tr>
            ))}
            {lista.length === 0 && (
              <tr>
                <td colSpan={6} className="px-3 py-4 text-center text-slate-500">
                  Sem utilizadores.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {aberto && (
        <UtilizadorForm
          inicial={editar}
          emitentes={emitentes}
          onClose={() => setAberto(false)}
          onGravado={async () => {
            setAberto(false)
            await carregar()
          }}
        />
      )}
    </div>
  )
}

function UtilizadorForm({
  inicial,
  emitentes,
  onClose,
  onGravado,
}: {
  inicial: Utilizador | null
  emitentes: EmitenteLite[]
  onClose: () => void
  onGravado: () => void
}) {
  const [username, setUsername] = useState(inicial?.username ?? '')
  const [nomeCompleto, setNomeCompleto] = useState(inicial?.nome_completo ?? '')
  const [password, setPassword] = useState('')
  const [perfil, setPerfil] = useState<Perfil>(inicial?.perfil ?? 'faturacao')
  const [ativo, setAtivo] = useState(inicial?.ativo ?? true)
  const [emitentesIds, setEmitentesIds] = useState<number[]>(
    inicial?.emitentes_ids ?? [],
  )
  const [erro, setErro] = useState<string | null>(null)
  const [aEnviar, setAEnviar] = useState(false)

  const isAdmin = perfil === 'administrador'

  function toggleEmitente(id: number) {
    setEmitentesIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    )
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setAEnviar(true)
    try {
      if (inicial) {
        const payload: Record<string, unknown> = {
          nome_completo: nomeCompleto,
          perfil,
          ativo,
        }
        if (password) payload.password = password
        if (!isAdmin) payload.emitentes_ids = emitentesIds
        await api(`/api/utilizadores/${inicial.id}`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        })
      } else {
        await api('/api/utilizadores', {
          method: 'POST',
          body: JSON.stringify({
            username,
            nome_completo: nomeCompleto,
            password,
            perfil,
            ativo,
            emitentes_ids: isAdmin ? [] : emitentesIds,
          }),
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
      <form
        onSubmit={onSubmit}
        className="bg-white p-6 rounded shadow w-full max-w-lg space-y-3 max-h-[90vh] overflow-auto"
      >
        <h2 className="text-lg font-semibold">
          {inicial ? 'Editar utilizador' : 'Novo utilizador'}
        </h2>

        <label className="block">
          <span className="block text-sm font-medium mb-1">Username *</span>
          <input
            className={inp}
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            disabled={!!inicial}
            required
          />
        </label>

        <label className="block">
          <span className="block text-sm font-medium mb-1">Nome completo *</span>
          <input
            className={inp}
            value={nomeCompleto}
            onChange={(e) => setNomeCompleto(e.target.value)}
            required
          />
        </label>

        <label className="block">
          <span className="block text-sm font-medium mb-1">
            Password {inicial ? '(deixe em branco para manter)' : '*'}
          </span>
          <input
            type="password"
            className={inp}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required={!inicial}
            minLength={4}
          />
        </label>

        <label className="block">
          <span className="block text-sm font-medium mb-1">Perfil *</span>
          <select
            className={inp}
            value={perfil}
            onChange={(e) => setPerfil(e.target.value as Perfil)}
          >
            {PERFIS.map((p) => (
              <option key={p.valor} value={p.valor}>
                {p.label}
              </option>
            ))}
          </select>
        </label>

        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={ativo}
            onChange={(e) => setAtivo(e.target.checked)}
          />
          Conta ativa
        </label>

        {!isAdmin && (
          <div className="border-t border-slate-200 pt-3">
            <p className="text-sm font-medium mb-2">
              Emitentes a que este utilizador tem acesso
            </p>
            {emitentes.length === 0 && (
              <p className="text-xs text-slate-500">
                Ainda não existem emitentes criados.
              </p>
            )}
            <div className="space-y-1">
              {emitentes.map((e) => (
                <label key={e.id} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={emitentesIds.includes(e.id)}
                    onChange={() => toggleEmitente(e.id)}
                  />
                  {e.nome} <span className="text-xs text-slate-400">({e.nuit})</span>
                </label>
              ))}
            </div>
            <p className="text-xs text-slate-500 mt-2">
              Precisa de pelo menos 1 emitente para utilizadores não-admin.
            </p>
          </div>
        )}
        {isAdmin && (
          <p className="text-xs text-slate-500 border-t border-slate-200 pt-3">
            Administradores têm acesso a todos os emitentes. Não precisa de atribuir.
          </p>
        )}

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
            disabled={aEnviar || (!isAdmin && emitentesIds.length === 0)}
            className="px-3 py-1.5 bg-slate-900 text-white rounded text-sm disabled:opacity-50"
          >
            {aEnviar ? 'A guardar…' : 'Guardar'}
          </button>
        </div>
      </form>
    </div>
  )
}