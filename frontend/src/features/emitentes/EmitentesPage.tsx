import { FormEvent, useEffect, useState } from 'react'
import { api } from '@/lib/api'
import type { Emitente } from './types'

const inp =
  'w-full border border-slate-300 rounded px-3 py-2 text-sm disabled:bg-slate-100'

export function EmitentesPage() {
  const [lista, setLista] = useState<Emitente[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [aberto, setAberto] = useState(false)
  const [editar, setEditar] = useState<Emitente | null>(null)

  async function carregar() {
    try {
      const dados = await api<Emitente[]>('/api/emitentes')
      setLista(dados)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro')
    }
  }

  useEffect(() => {
    carregar()
  }, [])

  async function alternarAtivo(e: Emitente) {
    try {
      await api(`/api/emitentes/${e.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ ativo: !e.ativo }),
      })
      await carregar()
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro')
    }
  }

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold text-slate-800">Emitentes</h1>
          <p className="text-sm text-slate-500">
            Cada emitente tem a sua própria base de dados (clientes, artigos, séries, documentos).
          </p>
        </div>
        <button
          onClick={() => {
            setEditar(null)
            setAberto(true)
          }}
          className="px-3 py-1.5 bg-slate-900 text-white rounded text-sm"
        >
          Novo emitente
        </button>
      </div>

      {erro && <div className="text-sm text-red-600">{erro}</div>}

      <div className="bg-white border border-slate-200 rounded overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-100 text-left">
            <tr>
              <th className="px-3 py-2">Nome</th>
              <th className="px-3 py-2">NUIT</th>
              <th className="px-3 py-2">Ficheiro BD</th>
              <th className="px-3 py-2">Estado</th>
              <th className="px-3 py-2"></th>
            </tr>
          </thead>
          <tbody>
            {lista.map((e) => (
              <tr key={e.id} className="border-t border-slate-100">
                <td className="px-3 py-2 font-medium">{e.nome}</td>
                <td className="px-3 py-2">{e.nuit}</td>
                <td className="px-3 py-2 font-mono text-xs">{e.db_filename}</td>
                <td className="px-3 py-2">
                  {e.ativo ? (
                    <span className="text-green-700">Ativo</span>
                  ) : (
                    <span className="text-red-700">Inativo</span>
                  )}
                </td>
                <td className="px-3 py-2 text-right space-x-3 whitespace-nowrap">
                  <button
                    onClick={() => {
                      setEditar(e)
                      setAberto(true)
                    }}
                    className="text-xs text-blue-600 hover:underline"
                  >
                    Editar
                  </button>
                  <button
                    onClick={() => alternarAtivo(e)}
                    className="text-xs text-amber-700 hover:underline"
                  >
                    {e.ativo ? 'Inativar' : 'Reativar'}
                  </button>
                </td>
              </tr>
            ))}
            {lista.length === 0 && (
              <tr>
                <td colSpan={5} className="px-3 py-4 text-center text-slate-500">
                  Sem emitentes.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {aberto && (
        <EmitenteForm
          inicial={editar}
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

function EmitenteForm({
  inicial,
  onClose,
  onGravado,
}: {
  inicial: Emitente | null
  onClose: () => void
  onGravado: () => void
}) {
  const [nome, setNome] = useState(inicial?.nome ?? '')
  const [nuit, setNuit] = useState(inicial?.nuit ?? '')
  const [erro, setErro] = useState<string | null>(null)
  const [aEnviar, setAEnviar] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setAEnviar(true)
    try {
      if (inicial) {
        await api(`/api/emitentes/${inicial.id}`, {
          method: 'PATCH',
          body: JSON.stringify({ nome, nuit }),
        })
      } else {
        await api('/api/emitentes', {
          method: 'POST',
          body: JSON.stringify({ nome, nuit }),
        })
      }
      onGravado()
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro')
    } finally {
      setAEnviar(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
      <form
        onSubmit={onSubmit}
        className="bg-white p-6 rounded shadow w-full max-w-md space-y-3"
      >
        <h2 className="text-lg font-semibold">
          {inicial ? 'Editar emitente' : 'Novo emitente'}
        </h2>
        <label className="block">
          <span className="block text-sm font-medium mb-1">Nome *</span>
          <input
            className={inp}
            value={nome}
            onChange={(e) => setNome(e.target.value)}
            required
          />
        </label>
        <label className="block">
          <span className="block text-sm font-medium mb-1">NUIT *</span>
          <input
            className={inp}
            value={nuit}
            onChange={(e) => setNuit(e.target.value.replace(/\D/g, ''))}
            maxLength={9}
            minLength={9}
            required
          />
        </label>
        {!inicial && (
          <p className="text-xs text-slate-500">
            Ao criar, é gerada automaticamente uma nova base de dados em
            <code className="mx-1">data/emitentes/</code> com o schema completo.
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