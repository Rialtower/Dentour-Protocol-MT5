# Inicio rápido para principiantes

Esta guía está pensada para usar **Dentour Protocol MT5** sin conocimientos de programación.

## 1. Requisitos

- Windows de 64 bits.
- MetaTrader 5 instalado y con tu sesión iniciada (no hace falta dejarlo abierto: la aplicación puede abrirlo automáticamente al descargar datos).
- Python instalado y entorno virtual `.venv` con dependencias de `requirements.txt`.

## 2. Arrancar la aplicación

Desde PowerShell en la carpeta del proyecto:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app:app --reload
```

Luego abre tu navegador en:

- Pantalla de bienvenida: `http://127.0.0.1:8000/welcome`
- Panel principal: `http://127.0.0.1:8000/`

## 3. Flujo diario recomendado

1. **Descargar datos históricos:** en el panel principal elige *"Un día"* (por defecto ayer) o *"Rango de fechas"* y pulsa **Descargar datos históricos**. Solo se descargan días cerrados; el día de hoy estará disponible después de medianoche (hora Colombia).
2. **Revisar cobertura en Data Lake:** entra a **Data Lake** en la barra superior para ver en verde los días guardados y en rojo los días sin archivo (incluye fines de semana y festivos).
3. **Explorar el mercado:**
   - **Inicio (`/`):** elige fecha, temporalidad (*1 hora*, *15 min* o *1 min*) y sesión (*Asia*, *Londres*, *Nueva York*, *Día completo* o *Personalizada*), luego pulsa **Analizar**.
   - **War Room (`/war-room/`):** elige un mes ya cerrado para ver niveles clave, volatilidad y barridos.
   - **Novedades (`/news/`):** consulta el resumen del mes actual y usa **Mes anterior / Mes siguiente** para comparar.
   - **Glosario (`/glossary/`):** usa los iconos `?` junto a cualquier término o busca/filtra por categoría directamente en el glosario.
4. **Tema oscuro / claro:** usa el botón de la esquina superior derecha; tu preferencia se guarda automáticamente en el navegador.
