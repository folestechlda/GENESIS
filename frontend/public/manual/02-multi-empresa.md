# 2. Multi-Empresa (Emitentes)

O Genesis permite gerir **várias empresas no mesmo computador**, com dados totalmente isolados entre elas. Cada empresa é um **emitente**.

## Alternar entre emitentes

No **rodapé** de qualquer ecrã, existe um seletor:

![Seletor de emitentes no rodapé](img/02-seletor.png)

1. Clique no seletor.
2. Escolha a empresa.
3. O sistema **recarrega automaticamente** e mostra apenas os dados daquela empresa.

## Como funciona (resumo técnico)

- Cada emitente tem a sua **própria base de dados** (`emitentes/1.db`, `emitentes/2.db`, etc.).
- Um emitente **nunca vê** os dados de outro.
- O backup inclui **todas** as empresas num único `.zip`.

## Criar uma nova empresa

1. Vá a **Ferramentas → Emitentes**.
2. Clique em **Novo emitente**.
3. Preencha o **Nome** e o **NUIT**.
4. Clique em **Guardar**.

O sistema cria automaticamente:
- Base de dados vazia
- 12 séries (uma por cada tipo de documento)
- 3 impostos (IVA 16%, IVA 0%, Isento)
- 6 métodos de pagamento
- Consumidor Final

Depois, a nova empresa aparece no seletor do rodapé.

## Atribuir utilizadores

Um utilizador não-administrador só vê as empresas que lhe forem atribuídas. Para atribuir:

1. Vá a **Ferramentas → Utilizadores**.
2. Edite o utilizador.
3. Marque as empresas a que deve ter acesso.
4. Guardar.

![Atribuir emitentes a um utilizador](img/02-atribuir-utilizador.png)