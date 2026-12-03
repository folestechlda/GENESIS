# 6. Documentos Fiscais e Não Fiscais

## Documentos **fiscais** (entram no SAF-T)

| Tipo | Nome | Quando usar |
|---|---|---|
| **FT** | Fatura | Venda normal |
| **VD** | Venda a Dinheiro | Venda paga no ato |
| **FS** | Fatura Simplificada | Venda a consumidor final (sem NUIT) |
| **NC** | Nota de Crédito | Anular/devolver total ou parcialmente uma FT/VD/FS |
| **ND** | Nota de Débito | Acrescentar valor a uma FT/VD/FS |
| **RC** | Recibo | Comprovativo de pagamento |

## Documentos **não fiscais** (não entram no SAF-T)

| Tipo | Nome | Quando usar |
|---|---|---|
| **COT** | Cotação | Orçamento para o cliente |
| **PRO** | Proforma | Fatura preliminar |
| **GR** | Guia de Remessa | Acompanha mercadoria |
| **PO** | Ordem de Compra | Pedido do cliente (P.O.) |
| **OS** | Ordem de Serviço | Trabalho/serviço a executar |
| **RQ** | Requisição | Pedido interno |

## Criar Nota de Crédito

1. Abra a fatura original.
2. Clique em **Emitir NC**.
3. O sistema pré-preenche com as linhas da fatura.
4. Ajuste as quantidades a creditar.
5. Finalizar.

> A NC tem de referenciar a fatura original. O PDF mostra "Fatura de referência: FT 2026/001".

![Nota de Crédito](img/06-nc.png)

## Emitir Recibo

1. Abra a fatura paga.
2. Vá à secção **Pagamentos**.
3. Clique em **Emitir Recibo**.
4. Escolha a série **RC**.
5. Finalizar.

O PDF do recibo mostra:
- Cliente
- **Meios de pagamento** (Numerário, M-Pesa, etc.)
- **Contas bancárias** do emitente
- Documentos liquidados