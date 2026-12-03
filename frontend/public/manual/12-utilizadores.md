# 12. Utilizadores e Permissões

## Perfis disponíveis

| Perfil | Permissões |
|---|---|
| **Administrador** | Acesso total. Vê todos os emitentes. |
| **Faturação** | Emite documentos. Só vê emitentes atribuídos. |
| **Contabilista** | Vê relatórios e exporta ficheiros fiscais. |
| **Auditor** | Apenas leitura. Ideal para revisão externa. |

## Criar utilizador

1. **Ferramentas → Utilizadores**.
2. Clique em **Novo utilizador**.
3. Preencha:
   - **Username**
   - **Nome completo**
   - **Password** (mínimo 4 caracteres)
   - **Perfil**
4. Se **não for administrador**, marque as **empresas a que tem acesso**.
5. Guardar.

![Novo utilizador](img/12-utilizador.png)

## Segurança

- Tentativas de login falhadas **bloqueiam a conta** temporariamente (após 5 tentativas).
- As passwords são guardadas com **Argon2** (não reversível).
- O **trilho de auditoria** registra todas as ações.

## Recuperar password do admin

Se perder a password do admin:

1. Abra o ficheiro `data/recovery_code.txt` (no diretório de instalação).
2. No ecrã de login, clique em **Esqueci a password**.
3. Introduza o código e defina nova password.

> O `recovery_code.txt` é gerado automaticamente no primeiro arranque. **Guarde-o em local seguro.**