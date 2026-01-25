# Frontend Angular - Buscador de Ofertas

Este es el frontend Angular para la interfaz visual del buscador de ofertas de trabajo.

## Requisitos

- Node.js 18 o superior
- npm o pnpm

## Instalación

```bash
cd frontend
npm install
```

## Desarrollo

Para ejecutar en modo desarrollo (con hot-reload):

```bash
npm start
```

Esto iniciará el servidor de desarrollo en `http://localhost:4200` con proxy configurado hacia la API en `http://localhost:8000`.

**Importante:** Asegúrate de que el servidor backend esté corriendo:

```bash
# En otra terminal, desde la raíz del proyecto
python run.py servidor
```

## Compilación para Producción

Para compilar el frontend para servir desde FastAPI:

```bash
npm run build:prod
```

Esto generará los archivos estáticos en `dist/buscador-ofertas/browser/` que serán servidos automáticamente por FastAPI.

## Estructura

```
src/
├── app/
│   ├── guards/           # Guards de autenticación
│   ├── interceptors/     # Interceptores HTTP (auth token)
│   ├── pages/            # Componentes de páginas
│   │   ├── login/        # Página de login con PIN
│   │   ├── ofertas/      # Lista de ofertas con filtros
│   │   ├── health/       # Estado de conectores
│   │   └── config/       # Visualización de configuración
│   ├── services/         # Servicios para comunicación con API
│   ├── app.component.ts  # Componente principal con navbar
│   └── app.routes.ts     # Configuración de rutas
├── index.html
├── main.ts
└── styles.scss           # Estilos globales
```

## Autenticación

El frontend usa autenticación por PIN:
- PIN por defecto: `1234`
- El token se guarda en localStorage
- Expira en 24 horas

## Notas

- Los componentes usan Angular 18 standalone (sin NgModules)
- Se usa Signals para estado reactivo
- Estilos inline en cada componente para facilitar mantenimiento
