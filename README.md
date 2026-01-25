# Buscador automático de ofertas de trabajo de Mantenimiento en México

## 🎯 Objetivo
Script portable en Python 3.11+ que automatiza la búsqueda diaria de vacantes relacionadas con mantenimiento/facilities en portales populares mexicanos, filtra por salario, deduplica resultados y envía un resumen por correo Gmail.

## 🧱 Estructura del proyecto
```
script de búsqueda de mtto/
├── config/
│   ├── default_config.yaml
│   └── templates/
│       └── correo_basico.html
├── data/
├── exports/
├── logs/
├── src/
│   ├── cli.py
│   ├── core/
│   │   ├── aggregator.py
│   │   ├── filters.py
│   │   ├── models.py
│   │   ├── persistence.py
│   │   ├── scheduler.py
│   │   └── service.py
│   ├── connectors/
│   │   ├── base.py
│   │   ├── bumeran.py
│   │   ├── computrabajo.py
│   │   ├── indeed.py
│   │   ├── jobrapido.py
│   │   ├── linkedin.py
│   │   └── occ.py
│   └── utils/
│       ├── config.py
│       ├── emailer.py
│       ├── gemini_client.py
│       └── logger.py
├── tasks/
│   └── task_scheduler_plantilla.xml
├── tests/
│   └── test_filters.py
├── .env.example
├── PLAN_PROYECTO_BUSQUEDA_EMPLEO.md
├── requirements.txt
└── run.py
```

## ⚙️ Instalación
1. Clona o copia el proyecto.
2. Crea y activa un entorno virtual (recomendado):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Instala dependencias:
   ```powershell
   pip install -r requirements.txt
   ```
4. Contenido de `.env` y completa tus credenciales:
   - `GMAIL_USERNAME`: correo Gmail que envía.
   - `GMAIL_APP_PASSWORD`: contraseña de aplicación (no la personal).
   - `GMAIL_RECIPIENT`: destinatario.
   - `GEMINI_API_KEY`: clave para Gemini Pro 2.5 (opcional si quieres LinkedIn vía LLM).
   - `TIMEZONE`: `America/Mexico_City` por defecto.

## 🛠 Configuración
El archivo `config/default_config.yaml` define palabras clave, plataformas activas, salario mínimo, persistencia y notificaciones.

Claves relevantes:
- `plataformas_activas`: puedes activar/desactivar conectores (`indeed`, `computrabajo`, `occ`, `bumeran`, `jobrapido`, `linkedin`).
- `salario_minimo`: 40000 MXN por defecto.
- `persistencia`: guarda en SQLite (`data/ofertas.db`) y exporta CSV (`exports/ofertas_mantenimiento.csv`).
- `notificaciones.enviar_correo`: activa/desactiva envío por Gmail.
- `scheduler`: hora, minuto y zona horaria para ejecución diaria.

## ▶️ Uso rápido
Ejecuta desde la raíz con el entorno virtual activo:

```powershell
python run.py buscar
```

### Opciones clave
- `--ruta-config`: ruta alternativa al YAML.
- `--enviar-correo / --no-enviar-correo`: fuerza envío o lo desactiva temporalmente.

### Programar ejecución continua
```powershell
python run.py programar
```
Mantén la terminal abierta. El scheduler usa la zona horaria de la configuración y envía el correo aun si no hay nuevas ofertas.

### Enviar correo manual
```powershell
python run.py enviar-correo
```
Genera una nueva búsqueda y manda correo inmediatamente.

## 📝 Programación en Windows Task Scheduler
1. Duplica `tasks\task_scheduler_plantilla.xml` y reemplaza:
   - `${SCRIPT_PATH}` por la ruta ABS del script PowerShell preparado (ej. `C:\ruta\run_daily.ps1`).
   - `${PROJECT_DIR}` por la carpeta del proyecto.
2. Crea `run_daily.ps1` con contenido similar:
   ```powershell
   $env:PYTHONPATH = "C:\ruta\al\proyecto"
   $venv = "C:\ruta\al\proyecto\.venv\Scripts\Activate.ps1"
   . $venv
   python run.py buscar
   ```
3. Abre el Programador de tareas → Importar tarea → selecciona el XML editado → ajusta credenciales si lo requiere.
4. Asegúrate de que la trigger esté fijada a las 10:00 AM hora centro.

## 📦 Persistencia y exportes
- SQLite: `data/ofertas.db` se crea automáticamente.
- CSV: se actualiza cada ejecución en `exports/ofertas_mantenimiento.csv`.
- Logs: `logs/busqueda_mantenimiento.log` con rotación automática.

## 🔐 Envío de correo
- Usa SMTP de Gmail (puerto 587, STARTTLS).
- Requiere contraseña de aplicación (configuración de seguridad de Google).
- Si no hay ofertas nuevas, se envía un correo con el mensaje solicitado.

## 🤖 Conector LinkedIn vía Gemini
- Actívalo sólo si proporcionas `GEMINI_API_KEY`.
- Usa `google-generativeai` para pedir enlaces a LinkedIn. Se recomienda monitorear costos y términos de uso.

## 🧪 Pruebas
Ejecuta tests:
```powershell
pytest
```

## 🌐 Portabilidad
- 100% Python, dependencias gestionadas en `requirements.txt`.
- Configuración por YAML + `.env` → fácil de migrar a otro equipo.
- Scheduler embebido (`python run.py programar`) y plantilla XML para Programador de tareas.
- Logs, datos y exports en carpetas dedicadas, fáciles de respaldar.

## 🚀 Próximos pasos sugeridos
- Añadir más conectores (Empleo.gob.mx, Glassdoor, etc.).
- Analítica en dashboard ligero (Streamlit ó Power BI con CSV).
- Alertas incrementales (solo novedades respecto a la última ejecución).
- Manejo más robusto de scraping cuando las páginas cambian su estructura.
