# Backups y recuperación

El único estado histórico persistente del proyecto es la carpeta `data_lake/` (y el archivo local `local_analytics.duckdb` si se crea).

## Respaldo recomendado

Copia periódicamente `data_lake/` a un disco externo o almacenamiento privado cifrado respetando las condiciones de uso de tu bróker.

## Recuperación ante archivos faltantes o corruptos

1. Identifica los días faltantes en `/datalake/`.
2. Vuelve a descargarlos desde `/` (**Descargar datos históricos**) o por CLI:

```powershell
python ingest.py --start-date 2026-08-01 --end-date 2026-08-05
```

La escritura atómica (`_temp.parquet` + `os.replace`) evita dejar archivos Parquet truncados si una ingesta falla a mitad de camino.
