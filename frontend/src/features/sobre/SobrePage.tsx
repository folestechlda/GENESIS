import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '@/lib/api'

type Empresa = {
  designacao: string
  nuit: string
  morada: string
  telefone: string | null
  email: string | null
  numero_certificacao: string | null
}

const APP_VERSION = '1.0.5'

export function SobrePage() {
  const [empresa, setEmpresa] = useState<Empresa | null>(null)

  useEffect(() => {
    ;(async () => {
      try {
        const e = await api<Empresa | null>('/api/empresa')
        setEmpresa(e)
      } catch {
        // sem empresa configurada, ignora
      }
    })()
  }, [])

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-lg font-semibold text-slate-800">Sobre o Genesis SGE</h1>
        <p className="text-sm text-slate-500">
          Sistema de Gestão Empresarial 
          Faturação, fiscalidade e multi-empresa.
        </p>
      </div>

      {/* Cartão de versão */}
      <div className="bg-white border border-slate-200 border-t-4 border-t-slate-800 p-5 space-y-2">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-slate-800">Genesis SGE</h2>
            <p className="text-sm text-slate-500">Sistema de Gestão Empresarial</p>
          </div>
          <div className="text-right">
            <p className="text-2xl font-bold text-slate-800">v{APP_VERSION}</p>
          </div>
        </div>
        <div className="border-t border-slate-100 pt-2 mt-2 text-xs text-slate-600">
          <p>Desenvolvido por <strong>Folestech, Lda</strong></p>
          <p>Conforme com a legislação fiscal da República de Moçambique.</p>
        </div>
      </div>

      {/* Botão Manual */}
      <Link
        to="/sobre/manual"
        className="block bg-gradient-to-r from-slate-800 to-slate-700 text-white rounded p-5 hover:from-slate-900 hover:to-slate-800 transition-colors"
      >
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold">📖 Manual de Utilização</h3>
            <p className="text-sm text-slate-300 mt-1">
              Guia completo com instruções passo a passo e imagens.
            </p>
          </div>
          <span className="text-2xl">→</span>
        </div>
      </Link>

      {/* Empresa atual */}
      {empresa && (
        <div className="bg-white border border-slate-200 p-5 space-y-2">
          <h3 className="text-sm font-semibold text-slate-800">Emitente ativo</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-1 text-sm">
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-500">Designação</span>
              <span className="font-medium text-slate-800">{empresa.designacao}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-500">NUIT</span>
              <span className="font-mono text-slate-800">{empresa.nuit}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-500">Telefone</span>
              <span className="text-slate-800">{empresa.telefone || '—'}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-100">
              <span className="text-slate-500">Email</span>
              <span className="text-slate-800">{empresa.email || '—'}</span>
            </div>
            <div className="flex justify-between py-1 border-b border-slate-100 md:col-span-2">
              <span className="text-slate-500">Nº Certificação</span>
              <span className="text-slate-800">{empresa.numero_certificacao || '—'}</span>
            </div>
          </div>
        </div>
      )}

      {/* Suporte */}
      <div className="bg-slate-50 border border-slate-200 p-5 space-y-2 text-sm">
        <h3 className="font-semibold text-slate-800">Suporte técnico</h3>
        <p className="text-slate-600">
          Para questões técnicas, contacte:
        </p>
        <ul className="text-slate-700 space-y-1">
          <li>📧 <strong>suporte@folestech.co.mz</strong></li>
          <li>📞 <strong>+258 87 193 1272</strong></li>
          <li>🌐 <strong>www.folestech.co.mz</strong></li>
        </ul>
      </div>

      {/* Tecnologia */}
      <div className="bg-white border border-slate-200 p-5 text-xs text-slate-600 space-y-1">
        <h3 className="text-sm font-semibold text-slate-800 mb-2">Informação técnica</h3>
        <p>Backend: Python 3.12 · FastAPI · SQLAlchemy · SQLite</p>
        <p>Frontend: React 18 · TypeScript · Vite</p>
        <p>Assinatura digital: RSA / SHA-256</p>
        <p>Geração de PDF: ReportLab</p>
      </div>
    </div>
  )
}