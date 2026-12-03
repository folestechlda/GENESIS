import { useState } from 'react'
import { downloadWithAuth } from '@/lib/api'
import { useDialog } from '@/components/Dialog'

export function BackupPage() {
  const dialog = useDialog()
  const [aDescarregar, setADescarregar] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)

  async function descarregar() {
    setErro(null)
    setOk(null)
    setADescarregar(true)
    try {
      await downloadWithAuth('/api/backup/exportar', 'genesis-backup.zip')
      setOk('Backup descarregado. Guarde o ficheiro num local seguro.')
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro ao descarregar')
    } finally {
      setADescarregar(false)
    }
  }

  async function restaurar(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return

    const ok = await dialog.confirm({
      title: 'Restaurar backup?',
      message: 'ATENÇÃO: Todos os dados atuais serão substituídos pelo conteúdo do backup.',
      confirmText: 'Restaurar',
      variant: 'danger',
    })
    
    if (!ok) {
      e.target.value = '' // Limpa o input
      return
    }

  return (
    <div className="max-w-2xl space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-slate-800">Backup</h1>
        <p className="text-sm text-slate-500">
          Descarrega um ficheiro .zip com a base de dados principal (master) e a
          base de dados de cada emitente, além dos uploads e logotipos.
        </p>
      </div>

      <div className="bg-white border border-slate-200 rounded p-6 space-y-3">
        <p className="text-sm text-slate-700">
          O ficheiro .zip contém:
        </p>
        <ul className="text-sm text-slate-600 list-disc pl-5 space-y-1">
          <li><code>master.db</code> — registo dos emitentes e utilizadores</li>
          <li><code>emitentes/*.db</code> — dados de cada emitente (clientes, artigos, séries, documentos)</li>
          <li><code>uploads/</code> — logotipos e outros ficheiros</li>
        </ul>
        <button
          onClick={descarregar}
          disabled={aDescarregar}
          className="px-4 py-2 bg-slate-900 text-white rounded text-sm hover:bg-slate-800 disabled:opacity-50"
        >
          {aDescarregar ? 'A preparar…' : 'Descarregar backup (.zip)'}
        </button>
        {erro && <div className="text-sm text-red-600">{erro}</div>}
        {ok && <div className="text-sm text-green-700">{ok}</div>}
      </div>
    </div>
  )
}}