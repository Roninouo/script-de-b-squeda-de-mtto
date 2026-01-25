# Informe integral del software: Buscador automático de ofertas de Mantenimiento en México

Este documento describe a profundidad la arquitectura, funciones, flujo de datos, instalación, uso, configuración, automatización, solución de problemas y lineamientos de extensión del proyecto. Está pensado como memoria técnica para operar y evolucionar el sistema con confianza.

## 1. Objetivo y alcance
- Objetivo: recolectar ofertas relacionadas con "Mantenimiento" (y sinónimos) en plataformas mexicanas, aplicar filtros y enviar un resumen por correo diariamente a las 10:00 AM (zona America/Mexico_City).
- Alcance inicial: Indeed, Computrabajo, OCC, Bumeran, Jobrapido y LinkedIn (vía Gemini). Salidas a CSV y SQLite, notificación por correo Gmail.

## 2. Estructura del repositorio
```
.
├── config/
│   ├── default_config.yaml        # Parámetros de búsqueda, filtros, plataformas y persistencia
│   └── templates/
│       └── correo_basico.html     # Plantilla HTML de correo
├── data/                          # DB SQLite
├── exports/                       # CSVs de resultados
├── logs/                          # Logs rotativos
├── memory/
│   └── README.md                  # ESTE documento
├── src/
│   ├── cli.py                     # CLI principal (Typer)
│   ├── core/
│   │   ├── aggregator.py          # Orquestación de conectores + deduplicación
│   │   ├── filters.py             # Filtros por keywords/ubicación/salario
│   │   ├── models.py              # Modelo JobOffer
│   │   ├── persistence.py         # SQLite + CSV
│   │   ├── scheduler.py           # Scheduler diario embebido
│   │   └── service.py             # Servicio principal (une todo)
│   ├── connectors/
│   │   ├── base.py                # Clase base: GET con headers/UA/pausas y helpers
│   │   ├── indeed.py              # Conector Indeed
│   │   ├── computrabajo.py        # Conector Computrabajo
│   │   ├── occ.py                 # Conector OCC
│   │   ├── bumeran.py             # Conector Bumeran
│   │   ├── jobrapido.py           # Conector Jobrapido
│   │   └── linkedin.py            # Conector LinkedIn (vía Gemini)
│   └── utils/
│       ├── config.py              # Carga YAML + .env
│       ├── emailer.py             # Envío de correo Gmail con Jinja2
│       ├── gemini_client.py       # Cliente Gemini opcional
│       └── logger.py              # Loguru configurado
├── tasks/
│   └── task_scheduler_plantilla.xml # Plantilla para Programador de tareas (Windows)
├── tests/
│   └── test_filters.py            # Pruebas del filtrado
├── .env.example                   # Variables de entorno de ejemplo
├── PLAN_PROYECTO_BUSQUEDA_EMPLEO.md
├── README.md                      # Guía de uso rápida
├── requirements.txt
└── run.py                         # Entry point
```

## 3. Arquitectura y responsabilidades
- Conectores (`src/connectors/*.py`): uno por plataforma; hacen requests HTTP, parsean HTML con selectores y devuelven `List[JobOffer]`.
- Core:
  - `models.JobOffer`: entidad normalizada de oferta y `compute_id()` (para deduplicar).
  - `filters.JobFilter`: aplica filtros de palabras clave/ubicación/salario con normalización de acentos y fuzzy matching parcial.
  - `aggregator.Aggregator`: carga conectores activos, agrega resultados, aplica filtros y deduplicación.
  - `persistence.PersistenceManager`: guarda en SQLite y/o exporta CSV.
  - `service.JobSearchService`: orquesta búsqueda, persistencia y envío de correo.
  - `scheduler`: corre el servicio diariamente según zona horaria.
- Utils:
  - `config`: carga YAML, `.env` y provee objeto `Config` tipado.
  - `emailer`: arma y envía el correo vía SMTP Gmail usando una plantilla HTML.
  - `gemini_client`: consulta a Gemini para obtener enlaces (p. ej., de LinkedIn) cuando se activa.
  - `logger`: logging a consola y archivo con rotación.

## 4. Flujo del programa (end-to-end)
1. CLI lee configuración desde `config/default_config.yaml` (o ruta indicada) y `.env`.
2. `JobSearchService` instancia `Aggregator` y `PersistenceManager`.
3. `Aggregator` carga conectores listados en `plataformas_activas` y ejecuta `buscar(config)` en cada uno.
4. Se agregan todas las ofertas, se filtran (`JobFilter`) y se deduplican por `compute_id()`.
5. `PersistenceManager` guarda en SQLite y/o CSV según configuración.
6. Si `enviar_correo: true`, se arma el correo y se envía a `GMAIL_RECIPIENT`. Si no hay ofertas, se envía el mensaje de “sin resultados” requerido.
7. Con el scheduler embebido o el Programador de tareas de Windows se dispara el flujo diario a las 10:00 AM (America/Mexico_City).

## 5. Interfaces principales (contratos)
- Conector:
  - Entrada: `Config`
  - Salida: `Iterable[JobOffer]`
  - Errores: excepciones HTTP; se gestionan y registran en `Aggregator`.
- `JobOffer`:
  - Campos principales: `titulo`, `empresa`, `url`, `fuente`, `ubicacion`, opcionales (`modalidad`, `tipo_contrato`, `seniority`, `salario_min/max`, `moneda`, `fecha_publicacion`, `descripcion_resumen`).
  - `compute_id()`: SHA-256 de `titulo|empresa|url|fuente` en minúsculas.
- `JobFilter`:
  - Aplica: incluye/excluye keywords, chequea ubicación, valida `salario_minimo`.
  - Normaliza acentos y usa fuzzy matching parcial para robustez.
- `PersistenceManager`:
  - `guardar(ofertas)`: escribe en SQLite y/o CSV; `INSERT OR REPLACE` por id.
- `JobSearchService`:
  - `ejecutar_busqueda() -> List[JobOffer]` y `enviar_resultados(ofertas)`.

## 6. Instalación y configuración
- Requisitos: Python 3.11+ y acceso a internet.
- Pasos (Windows PowerShell):
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  Copy-Item .env.example .env
  # Edita .env para GMAIL_USERNAME, GMAIL_APP_PASSWORD, GMAIL_RECIPIENT y GEMINI_API_KEY (opcional)
  ```
- Ajusta `config/default_config.yaml` para palabras clave, plataformas, salario mínimo, persistencia, zona horaria y plantilla de correo.

## 7. Uso de la CLI
- Búsqueda inmediata y envío de correo (por defecto):
  ```powershell
  python run.py buscar
  ```
- Sin enviar correo:
  ```powershell
  python run.py buscar --no-enviar-correo
  ```
- Iniciar scheduler embebido (mantén la consola abierta):
  ```powershell
  python run.py programar
  ```
- Forzar envío de correo con nueva búsqueda:
  ```powershell
  python run.py enviar-correo
  ```

## 8. Automatización diaria (10:00 AM MX)
- Opción A (embebida): `python run.py programar` (usa `schedule` y `pytz`).
- Opción B (Windows Task Scheduler):
  1. Duplica `tasks\task_scheduler_plantilla.xml` y reemplaza `${SCRIPT_PATH}` y `${PROJECT_DIR}`.
  2. Crea `run_daily.ps1` con activación del venv y `python run.py buscar`.
  3. Importa la tarea en el Programador y ajusta la hora a 10:00 AM, zona centro.

## 9. Configuración detallada (YAML)
- `palabras_clave_incluir`: lista de términos buscados (normalizados a minúsculas por el loader).
- `palabras_clave_excluir`: términos a excluir.
- `ubicaciones`: términos de ubicación (partial match, sin acentos).
- `modalidades`: informativo para futuros filtros.
- `salario_minimo`: MXN/mes (si no hay salario en el anuncio, no filtra por ese criterio).
- `plataformas_activas`: `[indeed, computrabajo, occ, bumeran, jobrapido, linkedin]`.
- `limite_por_fuente`: recorte práctico por paginación.
- `notificaciones`: activar envío y plantilla.
- `persistencia`: SQLite/CSV y rutas.
- `frecuencia_diaria`: `hora/minuto/timezone`.

## 10. Seguridad, términos y cumplimiento
- Respetar TOS y robots.txt de cada portal; ajustar `limite_por_fuente` y no abusar de requests.
- Preferir APIs oficiales cuando existan; el conector LinkedIn está basado en Gemini para evitar scraping directo.
- Gmail: usar contraseña de aplicación (no la personal) y limitar permisos.

## 11. Solución de problemas
- No llegan correos: verifica `.env` (`GMAIL_USERNAME`, `GMAIL_APP_PASSWORD`, `GMAIL_RECIPIENT`) y que el correo no caiga en spam.
- Vacío de resultados: estructura del sitio pudo cambiar; revisa `src/connectors/*.py` y el log `logs/busqueda_mantenimiento.log`.
- Errores de import: reinstala dependencias (`pip install -r requirements.txt`), activa el venv, o revisa permisos en OneDrive.
- Horario incorrecto: confirma `TIMEZONE` en `.env` o en YAML y que el reloj del sistema esté correcto.
- Bloqueos temporales: incrementa pausas en `BaseConnector` y baja `limite_por_fuente`.

## 12. Extensión y mantenimiento
- Añadir conector: crea `src/connectors/<nombre>.py` implementando `Connector(BaseConnector)` con `buscar(config)` y añade `<nombre>` a `plataformas_activas`.
- Nuevos filtros: extiende `JobFilter` (p. ej., por tipo de contrato o modalidad) y actualiza pruebas.
- Métricas: se pueden exponer contadores y tiempos con una capa adicional o logs estructurados (JSON) para su análisis.

## 13. Pruebas y calidad
- Ejecuta:
  ```powershell
  pytest
  ```
- Se implementó una prueba del filtro por salario; se recomienda añadir pruebas para parsing de cada conector.

## 14. Roadmap
- Incrementales por “nuevas desde la última corrida”.
- Soporte de más portales y feeds oficiales.
- Panel de control ligero (Streamlit) y mejor manejo de cambios en HTML.

---
Última actualización: 2025-09-27

## Cambios recientes (CLI boolean flag fix)

- Fecha: 2025-09-27
- Archivo modificado: `src/cli.py`
- Problema detectado: al ejecutar `python run.py enviar-correo` la CLI fallaba durante la inicialización con la excepción de Click/Typer:
  "TypeError: Secondary flag is not valid for non-boolean flag." Esta excepción se lanza cuando Click intenta construir un objeto Flag con parámetros inconsistentes para la versión instalada.
- Causa: la opción booleana `enviar_correo` estaba declarada como `typer.Option(True, help=...)` sin especificar la forma de flag. En ciertas versiones de Typer/Click esa forma puede desencadenar la construcción de una bandera secundaria inválida.
- Solución aplicada: la declaración se cambió a usar la sintaxis explícita de bandera booleana:

```python
enviar_correo: bool = typer.Option(True, "--enviar-correo/--no-enviar-correo", help="Enviar correo con los resultados")
```

- Validación realizada:
  - Verificado Typer y Click en el entorno virtual: `typer 0.12.3`, `click 8.3.0`.
  - Se arrancó la CLI programáticamente y ya no aparece la excepción durante la fase de inicialización (el `--help` se puede mostrar y las invocaciones no fallan por el TypeError).

- Cómo probar localmente:
  1. Activa el entorno virtual:
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
  2. Mostrar ayuda (verifica que la CLI arranca):
     ```powershell
     python run.py --help
     ```
  3. Ejecutar la búsqueda sin enviar correo (prueba segura):
     ```powershell
     python run.py buscar --no-enviar-correo
     ```
  4. (Opcional) Forzar envío de correo usando credenciales en `.env` (hazlo solo si confirmas):
     ```powershell
     python run.py enviar-correo
     ```

- Notas y próximos pasos:
  - Si planeas usar la CLI desde otra instalación, asegúrate de que Typer/Click estén en versiones compatibles o mantener la sintaxis explícita de flags booleans.
  - Considerar añadir un test pequeño que importe `src.cli` y verifique que `typer.main.get_command()` no lanza excepción (para prevenir regresiones en cambios futuros de Typer/Click).

