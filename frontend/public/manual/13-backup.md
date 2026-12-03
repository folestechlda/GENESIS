# 13. Backup e Restauro

## Fazer backup

1. **Ferramentas → Backup**.
2. Clique em **Descarregar Backup (.zip)**.
3. Guarde o ficheiro `.zip` numa **pen drive** ou na **nuvem** (Google Drive, OneDrive).

O `.zip` contém:
- `master.db` (utilizadores + emitentes)
- `emitentes/*.db` (dados de cada empresa)
- `uploads/` (logotipos)
- `exports/` (SAF-T, e-Declarações)

![Fazer backup](img/13-backup.png)

## Restaurar backup

1. **Ferramentas → Backup**.
2. Clique em **Importar Backup**.
3. Escolha o ficheiro `.zip`.
4. O sistema restaura os dados.

> 💡 **Recomendado:** reinicie o programa após o restauro.

## Frequência recomendada

- **Diariamente** — no final do dia, antes de desligar.
- **Semanalmente** — cópia para pen drive.
- **Mensalmente** — cópia para a nuvem.

## Compatibilidade

Backups antigos são automaticamente **adaptados** ao schema atual. Se restaurar um backup de uma versão anterior (ex: antes das contas bancárias), o sistema cria as tabelas em falta e migra os dados legados.