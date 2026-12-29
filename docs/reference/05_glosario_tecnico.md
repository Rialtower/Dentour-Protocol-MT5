# Glosario técnico

- **Data Lake Hive:** organización de archivos en carpetas `tipo/year=YYYY/month=MM/day=DD/*.parquet`.
- **Intervalo semiabierto `[inicio, fin)`:** incluye el instante inicial y excluye el final para evitar duplicados en fronteras.
- **Escritura atómica:** escribir primero un archivo temporal y sustituir el destino con `os.replace`.
- **COT / UTC:** hora operativa de Colombia (`America/Bogota`, UTC-5) frente a Tiempo Universal Coordinado usado en disco.
- **FOUC:** parpadeo visual de tema sin aplicar; evitado mediante el script inline de `<head>` que lee `localStorage["dentour-theme"]`.
- **Tick volume:** número de actualizaciones de precio reportadas por MetaTrader 5 cuando no existe volumen centralizado.
- **ZSTD:** algoritmo de compresión rápido y eficiente usado en los archivos Parquet.
