export type TipoDocumentoFiscal =
  | 'FT' | 'VD' | 'FS'
  | 'NC' | 'ND' | 'RC'
  | 'COT' | 'PRO' | 'GR'
  | 'PO' | 'OS' | 'RQ'

export type EstadoDocumento = 'rascunho' | 'finalizado' | 'anulado'

export type Cliente = {
  id: number
  numero_formatado: string
  nuit: string
  nome: string
  morada: string
  telefone: string | null
}

export type Serie = {
  id: number
  tipo_documento: string
  prefixo: string
  ultimo_numero: number
  ativo: boolean
}

export type Artigo = {
  id: number
  codigo: string
  descricao: string
  unidade_id: number
  imposto_id: number
  preco_unitario: string
}

export type LinhaDocumento = {
  id: number
  artigo_id: number | null
  documento_origem_linha_id: number | null
  codigo: string
  descricao: string
  unidade: string
  quantidade: number
  preco_unitario: string
  desconto_percentual: string
  taxa_iva: string
  base_tributavel: string
  valor_iva: string
  total_linha: string
}

export type Documento = {
  id: number
  tipo_documento: TipoDocumentoFiscal
  fiscal: boolean
  serie_id: number
  numero: number
  numero_formatado: string
  data_documento: string
  data_vencimento: string | null
  condicao_pagamento: string | null
  moeda_id: number
  taxa_cambio: string
  cliente_id: number | null
  cliente_nome: string
  cliente_nuit: string
  cliente_morada: string
  cliente_numero: string | null
  cliente_contacto: string | null
  ordem_servico: string | null
  ordem_compra: string | null
  requisicao: string | null
  doc_origem_ref: string | null
  subtotal: string
  desconto_global_percentual: string
  desconto_global_valor: string
  total_iva: string
  total: string
  estado: EstadoDocumento
  motivo_anulacao: string | null
  banco: string | null
  nib: string | null
  conta: string | null
  observacoes: string | null
  hash: string | null
  assinatura: string | null
  documento_origem_id: number | null
  documento_destino_id: number | null
  criado_em: string
  finalizado_em: string | null
  anulado_em: string | null
  linhas: LinhaDocumento[]
}