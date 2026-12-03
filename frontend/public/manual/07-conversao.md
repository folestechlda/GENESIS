# 7. Conversão de Documentos

Uma **Ordem de Compra (PO)**, **Ordem de Serviço (OS)** ou **Requisição (RQ)** pode ser convertida diretamente numa **fatura**.

## Fluxo completo

1. Crie o documento (ex: PO).
2. **Finalize-o**.
3. Na lista de PO, clique em **Converter**.
4. Escolha:
   - **Tipo destino:** FT, VD ou FS
   - **Série destino**
   - **Data**
5. Clique em **Converter**.

O sistema cria um **rascunho de fatura** já preenchido com:
- Cliente
- Linhas do PO
- Referência `P.O. PO 2026/001` no campo "Doc. Origem"

![Converter PO em Fatura](img/07-converter.png)

## Referências cruzadas

- O **PO** fica com um badge **"Convertido"** na lista.
- Não pode ser convertido novamente.
- No PDF da fatura, aparece **"Doc. Origem: P.O. PO 2026/001"**.

## Referências externas do cliente

Se o cliente emitiu a referência **fora do sistema** (ex: o cliente enviou-te uma PO em papel), basta escrever o número no formulário da fatura, no bloco **"Referências do cliente"**:

- O.S.
- P.O. / O.C.
- Requisição
- Ref. Documento (livre)

Estes campos aparecem no PDF da fatura.

![Campos de referência](img/07-referencias.png)