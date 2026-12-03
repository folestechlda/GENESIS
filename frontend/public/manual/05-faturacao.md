# 5. Faturação

## Criar uma fatura

1. **Vendas → Faturas**.
2. Clique em **Nova fatura** (ou **Criar Nova**).
3. Preencha o cabeçalho:

| Campo | Descrição |
|---|---|
| **Tipo** | FT (Fatura), VD (Venda a Dinheiro), FS (Fatura Simplificada) |
| **Série** | Escolha a série (ex: `FT 2026`) |
| **Data** | Data de emissão |
| **Cliente** | Escolha o cliente |
| **Vencimento** | Opcional (data limite de pagamento) |
| **Cond. Pagamento** | Ex: "30 dias", "Pronto pagamento" |

4. **Adicione linhas** — clique em **+ Adicionar linha** e preencha:
   - Artigo
   - Quantidade
   - Preço unitário
   - Desconto (%)

5. **Preços com/sem IVA** — marque ou desmarque o checkbox **"Preços já incluem IVA"**:
   - **Marcado:** o preço inserido é o preço final (com IVA).
   - **Desmarcado:** o preço inserido é o preço base; o sistema calcula o IVA e o total.

6. Clique em **Guardar Rascunho**.
7. Reveja os dados e clique em **Finalizar**.

![Ecrã de criação de fatura](img/05-fatura.png)

> ⚠️ **Após finalizar, a fatura não pode ser editada.** Use Notas de Crédito (NC) para corrigir.

## Numeração sequencial

Cada tipo tem a sua série (`FT 2026`, `NC 2026`, `RC 2026`). O sistema garante **sequência contínua e sem falhas**. A auditoria de numeração fica em **Relatórios → Numeração**.

## IVA e totais

O sistema calcula automaticamente:
- **Base tributável** por taxa
- **Valor do IVA**
- **Total**

O resumo do IVA aparece no rodapé do PDF.

## Descontos

- **Desconto por linha:** aplicado antes do IVA.
- **Desconto global:** aplicado ao total no fim.

## Emitir o PDF

1. Depois de finalizada, abra o documento.
2. Clique em **PDF**.
3. O PDF é gerado com **Original** e **Duplicado**.