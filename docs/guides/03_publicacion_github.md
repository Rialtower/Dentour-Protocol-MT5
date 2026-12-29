# Publicación segura en GitHub

Antes de hacer `git add` / `git commit` / `git push`, comprueba que no se incluyan datos locales, credenciales ni artefactos temporales excluidos por `.gitignore`.

## Nunca deben subirse

- `.env`, `.env.*` (solo `.env.example` se versiona).
- `.venv/`, `__pycache__/`, `.pytest_cache/`, `.vscode/`.
- `data_lake/`, `*.parquet`, `*.duckdb`, `*.csv`, `*.tsv`, `*.arrow`, `*.feather`.
- `reports/`, `logs/`, `*.lock`, `backups/`.
- `MQL5/`, `MetaTrader*/`, `credentials.*`, `secrets.*`, `account_info.*`, `mt5_config.*`.

## Verificación previa

```powershell
git status
git diff --cached --name-only
git diff --cached
```
