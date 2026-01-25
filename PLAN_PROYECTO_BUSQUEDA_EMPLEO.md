### Plan de proyecto: Buscador automático de ofertas de trabajo de Mantenimiento en México

#### Objetivo
Desarrollar un sistema en Python que busque automáticamente ofertas de trabajo relacionadas con "Mantenimiento" en México, filtrando por criterios específicos, con interfaz web para visualización y enviando los resultados por correo electrónico diariamente.

---

## ✅ Implementaciones Completadas (v2.0 - Enero 2026)

### Interfaz Web y API REST
- **API REST con FastAPI** - Endpoints para gestión de ofertas, búsqueda, health checks y estadísticas
- **Autenticación por PIN** - Sistema simple de autenticación para uso local (PIN default: 1234)
- **Frontend Angular** - Interfaz visual con componentes para:
  - Lista de ofertas con paginación y filtros
  - Ejecución de búsquedas manuales
  - Visualización de estado de conectores
  - Panel de configuración y estadísticas

### Dashboard de Analítica
- **Dashboard Streamlit** (`dashboard.py`) - Gráficas interactivas con:
  - Ofertas por día (tendencias)
  - Distribución por fuente
  - Histograma de salarios
  - Top ubicaciones
  - Métricas de rendimiento de conectores
  - Actualización manual con F5

### Sistema de Métricas
- **Tabla `metricas_scraping`** en SQLite para registro histórico
- **Clase `MetricsCollector`** - Registra por cada scraping:
  - Duración en milisegundos
  - Ofertas encontradas vs filtradas
  - Tasa de éxito
  - Errores
- **Comando `python run.py metricas`** - Vista CLI de métricas

### Nuevos Conectores
- **Empleo.gob.mx** (`empleo_gob_mx.py`) - Portal oficial del gobierno
- **Glassdoor** (`glassdoor.py`) - Scraping anónimo (baja prioridad, puede fallar por anti-bot)

### Almacenamiento de HTML Raw
- **Columna `raw_html`** en tabla ofertas
- Cada conector guarda el HTML de la oferta en el campo `raw`
- Permite re-parseo futuro si cambian selectores

### Nuevos Comandos CLI
- `python run.py servidor` - Inicia servidor web (FastAPI + Angular)
- `python run.py metricas` - Muestra métricas de rendimiento
- `python run.py reparsear` - (Placeholder) Para re-parsear ofertas

---

## Especificaciones Originales

### Fuentes y alcance
1. Indeed, Computrabajo, OCC, LinkedIn, Bumeran, Jobrapido, **Empleo.gob.mx**, **Glassdoor**
2. Scraping web + LLM (Gemini Pro) para LinkedIn
3. Cobertura amplia de portales mexicanos

### Criterios de búsqueda
1. Palabras clave: 'Mantenimiento', 'Facilities Manager', 'Facility Manager', 'Servicios generales', 'Utilities', 'Maintenance', 'Manager'
2. Ubicación: México (cualquier estado, remoto incluido)
3. Cualquier empresa y tipo de posición
4. Salario ≥ 40,000 MXN mensuales
5. Cualquier tipo de contrato y jornada

### Frecuencia y volumen
1. Ejecución diaria a las 10:00 AM hora centro México
2. Sin límite de resultados
3. Deduplicación por URL+título+empresa

### Salida y notificaciones
1. Correo Gmail con links de ofertas
2. Asunto: "Ofertas de trabajo de Mantenimiento - [Fecha]"
3. Mensaje especial si no hay ofertas nuevas

### Infraestructura
1. Ejecución local en Windows 11
2. Python 3.11.9
3. SQLite para persistencia
4. Logs con rotación automática

---

## Próximos Pasos Sugeridos

- [ ] Agregar tests para los nuevos módulos (API, metrics, conectores)
- [ ] Implementar función de reparseo completa
- [ ] Agregar soporte para proxy rotativo (anti-bloqueo)
- [ ] Notificaciones push opcionales (además de email)
- [ ] Exportación a Excel con formato
- [ ] Modo "watch" para el dashboard (WebSocket)