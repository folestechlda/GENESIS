import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

type Secao = {
  slug: string
  titulo: string
  ficheiro: string
}

const SECOES: Secao[] = [
  { slug: 'introducao', titulo: '1. Introdução e Primeiro Acesso', ficheiro: '01-introducao.md' },
  { slug: 'multi-empresa', titulo: '2. Multi-Empresa (Emitentes)', ficheiro: '02-multi-empresa.md' },
  { slug: 'configuracao', titulo: '3. Configuração Inicial', ficheiro: '03-configuracao.md' },
  { slug: 'clientes-artigos', titulo: '4. Clientes e Artigos', ficheiro: '04-clientes-artigos.md' },
  { slug: 'faturacao', titulo: '5. Faturação', ficheiro: '05-faturacao.md' },
  { slug: 'documentos', titulo: '6. Documentos Fiscais e Não Fiscais', ficheiro: '06-documentos.md' },
  { slug: 'conversao', titulo: '7. Conversão de Documentos', ficheiro: '07-conversao.md' },
  { slug: 'pagamentos', titulo: '8. Pagamentos e Recibos', ficheiro: '08-pagamentos.md' },
  { slug: 'fecho-caixa', titulo: '9. Fecho de Caixa', ficheiro: '09-fecho-caixa.md' },
  { slug: 'fiscalidade', titulo: '10. Fiscalidade (SAF-T e e-Declaração)', ficheiro: '10-fiscalidade.md' },
  { slug: 'relatorios', titulo: '11. Relatórios', ficheiro: '11-relatorios.md' },
  { slug: 'utilizadores', titulo: '12. Utilizadores e Permissões', ficheiro: '12-utilizadores.md' },
  { slug: 'backup', titulo: '13. Backup e Restauro', ficheiro: '13-backup.md' },
  { slug: 'licenca', titulo: '14. Licenciamento', ficheiro: '14-licenca.md' },
]

export function ManualPage() {
  const { slug } = useParams<{ slug: string }>()
  const navigate = useNavigate()
  const [conteudo, setConteudo] = useState<string>('')
  const [erro, setErro] = useState<string | null>(null)
  const [aCarregar, setACarregar] = useState(false)

  const secaoAtual = useMemo(
    () => SECOES.find((s) => s.slug === slug) ?? SECOES[0],
    [slug],
  )

  useEffect(() => {
    if (!slug) {
      navigate(`/sobre/manual/${SECOES[0].slug}`, { replace: true })
    }
  }, [slug, navigate])

  useEffect(() => {
    if (!secaoAtual) return
    setACarregar(true)
    setErro(null)
    ;(async () => {
      try {
        const res = await fetch(`/manual/${secaoAtual.ficheiro}`)
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        const texto = await res.text()
        setConteudo(texto)
      } catch (e) {
        setErro(e instanceof Error ? e.message : 'Erro ao carregar secção')
        setConteudo('')
      } finally {
        setACarregar(false)
      }
    })()
  }, [secaoAtual])

  return (
    <div className="flex gap-6 max-w-6xl">
      {/* Sidebar */}
      <aside className="w-64 flex-shrink-0">
        <div className="sticky top-4 space-y-2">
          <Link
            to="/sobre"
            className="text-sm text-slate-500 hover:text-slate-800 block mb-3"
          >
            ← Voltar a Sobre
          </Link>
          <h2 className="text-base font-semibold text-slate-800 mb-2">
            Manual de Utilização
          </h2>
          <nav className="space-y-0.5">
            {SECOES.map((s) => (
              <Link
                key={s.slug}
                to={`/sobre/manual/${s.slug}`}
                className={`block text-sm px-3 py-2 rounded transition-colors ${
                  s.slug === secaoAtual.slug
                    ? 'bg-slate-800 text-white font-medium'
                    : 'text-slate-700 hover:bg-slate-100'
                }`}
              >
                {s.titulo}
              </Link>
            ))}
          </nav>
        </div>
      </aside>

      {/* Conteúdo */}
      <main className="flex-1 min-w-0">
        <article className="bg-white border border-slate-200 p-6 prose prose-slate max-w-none">
          {aCarregar && (
            <p className="text-sm text-slate-500">A carregar secção…</p>
          )}
          {erro && (
            <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">
              Erro ao carregar secção: {erro}. Confirma que o ficheiro existe em{' '}
              <code>frontend/public/manual/{secaoAtual.ficheiro}</code>.
            </div>
          )}
          {!aCarregar && !erro && (
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                h1: ({ children }) => (
                  <h1 className="text-2xl font-bold text-slate-800 border-b border-slate-200 pb-2 mb-4">
                    {children}
                  </h1>
                ),
                h2: ({ children }) => (
                  <h2 className="text-xl font-semibold text-slate-800 mt-6 mb-2">
                    {children}
                  </h2>
                ),
                h3: ({ children }) => (
                  <h3 className="text-lg font-semibold text-slate-700 mt-4 mb-2">
                    {children}
                  </h3>
                ),
                p: ({ children }) => (
                  <p className="text-sm text-slate-700 leading-relaxed mb-3">
                    {children}
                  </p>
                ),
                ul: ({ children }) => (
                  <ul className="list-disc pl-6 space-y-1 mb-3 text-sm text-slate-700">
                    {children}
                  </ul>
                ),
                ol: ({ children }) => (
                  <ol className="list-decimal pl-6 space-y-1 mb-3 text-sm text-slate-700">
                    {children}
                  </ol>
                ),
                li: ({ children }) => <li>{children}</li>,
                code: ({ children }) => (
                  <code className="bg-slate-100 px-1.5 py-0.5 rounded text-xs font-mono text-slate-800">
                    {children}
                  </code>
                ),
                pre: ({ children }) => (
                  <pre className="bg-slate-900 text-slate-100 p-3 rounded text-xs overflow-x-auto mb-3">
                    {children}
                  </pre>
                ),
                table: ({ children }) => (
                  <table className="w-full text-sm border border-slate-200 mb-4">
                    {children}
                  </table>
                ),
                th: ({ children }) => (
                  <th className="bg-slate-100 text-left px-3 py-2 border-b border-slate-200 font-semibold">
                    {children}
                  </th>
                ),
                td: ({ children }) => (
                  <td className="px-3 py-2 border-b border-slate-100">{children}</td>
                ),
                blockquote: ({ children }) => (
                  <blockquote className="border-l-4 border-amber-400 bg-amber-50 pl-4 py-2 my-3 text-sm text-slate-700 italic">
                    {children}
                  </blockquote>
                ),
                img: ({ src, alt }) => {
                  const url = typeof src === 'string' && src.startsWith('http')
                    ? src
                    : `/manual/${typeof src === 'string' ? src : ''}`
                  return (
                    <figure className="my-4">
                      <img
                        src={url}
                        alt={alt || ''}
                        className="border border-slate-200 rounded max-w-full"
                      />
                      {alt && (
                        <figcaption className="text-xs text-slate-500 text-center mt-2 italic">
                          {alt}
                        </figcaption>
                      )}
                    </figure>
                  )
                },
                a: ({ href, children }) => (
                  <a
                    href={href}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:underline"
                  >
                    {children}
                  </a>
                ),
                hr: () => <hr className="border-slate-200 my-6" />,
              }}
            >
              {conteudo}
            </ReactMarkdown>
          )}
        </article>

        {/* Navegação entre secções */}
        <div className="flex justify-between mt-4 text-sm">
          {(() => {
            const idx = SECOES.findIndex((s) => s.slug === secaoAtual.slug)
            const prev = idx > 0 ? SECOES[idx - 1] : null
            const next = idx < SECOES.length - 1 ? SECOES[idx + 1] : null
            return (
              <>
                {prev ? (
                  <Link
                    to={`/sobre/manual/${prev.slug}`}
                    className="text-slate-600 hover:text-slate-900 hover:underline"
                  >
                    ← {prev.titulo}
                  </Link>
                ) : (
                  <span />
                )}
                {next ? (
                  <Link
                    to={`/sobre/manual/${next.slug}`}
                    className="text-slate-600 hover:text-slate-900 hover:underline text-right"
                  >
                    {next.titulo} →
                  </Link>
                ) : (
                  <span />
                )}
              </>
            )
          })()}
        </div>
      </main>
    </div>
  )
}