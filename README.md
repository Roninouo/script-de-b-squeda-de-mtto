# 🔍 Buscador Automático de Ofertas de Trabajo

Sistema automatizado para búsqueda de vacantes de Mantenimiento/Facilities en México, con interfaz web visual, dashboard de analítica y notificaciones por email.

## ✨ Características

- **🤖 Scraping automatizado** de 7 portales de empleo (Indeed, Computrabajo, OCC, Bumeran, Jobrapido, Empleo.gob.mx, Glassdoor)
- **🖥️ Interfaz web Angular** para visualización y gestión intuitiva
- **📊 Dashboard Streamlit** para análisis de tendencias y métricas
- **📧 Notificaciones por email** con ofertas nuevas
- **🔒 Autenticación por PIN** para uso local seguro
- **💾 Persistencia en SQLite** con almacenamiento de HTML raw para reparseo
- **📈 Sistema de métricas** de rendimiento por conector

## 📦 Requisitos

- Python 3.11+
- Node.js 18+ (solo para desarrollo del frontend)
- Chrome/Chromium (para Playwright)

## 🚀 Instalación Rápida

### 1. Clonar e instalar dependencias Python

```bash
# Crear entorno virtual
python -m venv venv

# Activar entorno (Windows)
.\venv\Scripts\activate

# Activar entorno (Linux/Mac)
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Instalar Playwright browsers
playwright install chromium
```

### 2. Configurar variables de entorno

Crea un archivo `.env` en la raíz del proyecto:

```env
# Credenciales Gmail para notificaciones
GMAIL_USERNAME=tu_correo@gmail.com
GMAIL_APP_PASSWORD=tu_contraseña_de_aplicacion
GMAIL_RECIPIENT=destinatario@gmail.com

# PIN para la interfaz web (opcional, default: 1234)
APP_PIN=tu_pin_seguro

# Nivel de logging (opcional)
LOG_LEVEL=INFO
```

### 3. Instalar frontend Angular (opcional, para desarrollo)

```bash
cd frontend
npm install
cd ..
```

## 📖 Guía de Uso

### Interfaz de Línea de Comandos (CLI)

```bash
# Ver comandos disponibles
python run.py --help

# Ejecutar búsqueda inmediata
python run.py buscar

# Ejecutar búsqueda sin enviar correo
python run.py buscar --no-enviar-correo

# Iniciar búsqueda programada (diaria a las 10:00)
python run.py programar

# Verificar estado de conectores
python run.py health-check

# Ver métricas de rendimiento
python run.py metricas

# Iniciar servidor web con interfaz Angular
python run.py servidor

# Servidor con auto-recarga (desarrollo)
python run.py servidor --reload
```

### Interfaz Web (Angular + FastAPI)

1. **Iniciar el servidor:**
   ```bash
   python run.py servidor
   ```

2. **Abrir en el navegador:**
   - Interfaz web: http://localhost:8000
   - API docs (Swagger): http://localhost:8000/api/docs
   - API docs (ReDoc): http://localhost:8000/api/redoc

3. **Autenticación:**
   - PIN por defecto: `1234`
   - Cambiar con variable de entorno `APP_PIN`

4. **Funciones disponibles:**
   - 📋 **Ofertas**: Lista paginada con filtros por fuente, ubicación, salario
   - 🔍 **Búsqueda manual**: Ejecutar búsqueda desde la interfaz
   - ❤️ **Health Check**: Ver estado de cada conector
   - ⚙️ **Configuración**: Ver configuración actual y estadísticas

### Dashboard de Analítica (Streamlit)

```bash
# Iniciar dashboard
streamlit run dashboard.py
```

Abre http://localhost:8501 para ver:
- 📈 Ofertas por día
- 🥧 Distribución por fuente
- 💰 Histograma de salarios
- 📍 Top ubicaciones
- ⚡ Métricas de rendimiento de conectores

**Nota:** El dashboard se actualiza manualmente con F5 (sin auto-refresh).

## ⚙️ Configuración

Edita `config/default_config.yaml`:

```yaml
# Palabras clave para buscar
palabras_clave_incluir:
  - mantenimiento
  - facilities manager
  - servicios generales

# Filtros
salario_minimo: 40000
moneda: MXN
ubicaciones:
  - mexico

# Portales activos
plataformas_activas:
  - indeed
  - computrabajo
  - occ
  - bumeran
  - jobrapido
  - empleo_gob_mx
  # - glassdoor  # Descomenta para habilitar

# Horario de búsqueda automática
frecuencia_diaria:
  hora: 10
  minuto: 0
  timezone: America/Mexico_City
```

## 🗂️ Estructura del Proyecto

```
├── config/                 # Archivos de configuración
│   ├── default_config.yaml
│   └── templates/          # Plantillas de email
├── data/                   # Base de datos SQLite
├── exports/                # Exportaciones CSV
├── logs/                   # Logs y snapshots HTML
├── frontend/               # Aplicación Angular
│   ├── src/
│   │   ├── app/
│   │   │   ├── pages/      # Componentes de páginas
│   │   │   ├── services/   # Servicios HTTP
│   │   │   └── guards/     # Guards de autenticación
│   │   └── styles.scss     # Estilos globales
│   └── package.json
├── src/
│   ├── api/                # API REST FastAPI
│   │   ├── main.py         # App principal
│   │   ├── auth.py         # Autenticación PIN
│   │   ├── schemas.py      # Modelos Pydantic
│   │   └── routers/        # Endpoints
│   ├── cli.py              # Interfaz de comandos
│   ├── connectors/         # Scrapers por portal
│   │   ├── base.py         # Clase base HTTP
│   │   ├── browser_base.py # Clase base Playwright
│   │   ├── indeed.py
│   │   ├── computrabajo.py
│   │   ├── occ.py
│   │   ├── bumeran.py
│   │   ├── jobrapido.py
│   │   ├── empleo_gob_mx.py
│   │   └── glassdoor.py
│   ├── core/               # Lógica de negocio
│   │   ├── aggregator.py   # Orquestador de búsqueda
│   │   ├── filters.py      # Filtros de ofertas
│   │   ├── health.py       # Health checks
│   │   ├── metrics.py      # Sistema de métricas
│   │   ├── models.py       # Modelo JobOffer
│   │   ├── persistence.py  # SQLite + CSV
│   │   ├── scheduler.py    # Programador
│   │   └── service.py      # Servicio principal
│   └── utils/              # Utilidades
├── tests/                  # Tests unitarios
├── dashboard.py            # Dashboard Streamlit
├── run.py                  # Entry point
└── requirements.txt
```

## 🔌 API REST

### Endpoints principales

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/api/auth/login` | Autenticación con PIN |
| GET | `/api/ofertas` | Listar ofertas (paginado) |
| GET | `/api/ofertas/{id}` | Detalle de oferta |
| POST | `/api/busqueda/ejecutar` | Iniciar búsqueda (async) |
| GET | `/api/health` | Estado de conectores |
| GET | `/api/stats` | Estadísticas generales |
| GET | `/api/stats/config` | Configuración actual |

### Autenticación

```bash
# Obtener token
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"pin": "1234"}'

# Usar token
curl http://localhost:8000/api/ofertas \
  -H "Authorization: Bearer <token>"
```

## 📊 Métricas y Monitoreo

El sistema registra métricas de cada ejecución de scraping:

- **Tasa de éxito** por conector
- **Tiempo de respuesta** promedio
- **Ofertas encontradas** vs filtradas
- **Errores** por conector

Ver métricas:
```bash
python run.py metricas
```

## 🛠️ Desarrollo

### Compilar frontend para producción

```bash
cd frontend
npm run build:prod
cd ..
```

Los archivos compilados se sirven automáticamente desde FastAPI.

### Ejecutar tests

```bash
pytest tests/ -v
```

### Agregar nuevo conector

1. Crear archivo en `src/connectors/nuevo_portal.py`
2. Heredar de `BaseConnector` o `BrowserConnector`
3. Implementar método `buscar(config) -> Iterable[JobOffer]`
4. Agregar a `plataformas_activas` en config

## ⚠️ Notas Importantes

- **Glassdoor** tiene protecciones anti-bot agresivas; puede fallar frecuentemente
- Los conectores guardan **HTML raw** para permitir reparseo si cambian selectores
- El **PIN por defecto es 1234** - cámbialo en producción con `APP_PIN`
- El dashboard Streamlit corre en **puerto separado** (8501)

## 📝 Licencia

Este proyecto es de uso personal/educativo. Los portales de empleo tienen sus propios términos de servicio.

---

**Versión:** 2.0.0  
**Última actualización:** Enero 2026
