# 10. Fiscalidade (SAF-T e e-Declaração)

## Mapa de IVA

1. **Fiscalidade**.
2. Escolha o **ano** e **mês**.
3. O mapa mostra, por taxa:
   - IVA Liquidado (vendas)
   - IVA Dedutível (compras — quando existir)
   - Saldo

![Mapa de IVA](img/10-mapa-iva.png)

## e-Declaração

Gera o ficheiro mensal para submissão na plataforma **e-Declaração** da AT.

1. **Fiscalidade**.
2. Escolha o **ano** e **mês**.
3. Escolha o **formato:** XLSX ou XML.
4. Clique em **Gerar e-Declaração**.

O sistema cria automaticamente as **partes** necessárias (máx. 2 MB por ficheiro, conforme Aviso 40/AT/DGI/2025).

Depois, na lista de **Histórico de exportações**, clique em **Descarregar**.

## SAF-T (Moçambique)

Gera o ficheiro **SAF-T** com toda a faturação do mês.

1. **Fiscalidade**.
2. Escolha o **ano** e **mês**.
3. Clique em **Gerar SAF-T**.
4. Descarregue na lista de exportações.

> ⚠️ A estrutura do SAF-T aguarda a publicação do XSD oficial pela AT. O ficheiro atual é uma versão provisória.

## Integridade fiscal

Cada documento fiscal é assinado com **RSA** e tem um **hash SHA-256** encadeado. Qualquer tentativa de alteração é detetada.

O **trilho de auditoria** (Ferramentas → Auditoria) é imutável.