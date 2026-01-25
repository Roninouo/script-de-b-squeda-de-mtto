"""CLI principal para ejecutar el buscador de ofertas."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from .core.scheduler import configurar_scheduler
from .core.service import JobSearchService
from .utils.config import Config, load_config
from .utils.logger import configure_logger, get_logger

console = Console()
logger = get_logger(__name__)
app = typer.Typer(help="Automatización de ofertas de trabajo de Mantenimiento en México")

# Valores por defecto
DEFAULT_CONFIG = Path("config/default_config.yaml")
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000


def _cargar_config(ruta_config: Path) -> Config:
    config = load_config(ruta_config)
    return config


def _mostrar_resultados(ofertas) -> None:  # noqa: ANN001
    if not ofertas:
        console.print("[yellow]No se encontraron ofertas que coincidan con los filtros[/yellow]")
        return
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Título", style="cyan")
    table.add_column("Empresa")
    table.add_column("Ubicación")
    table.add_column("Fuente")
    table.add_column("Salario mínimo")
    table.add_column("Link", style="blue")

    for oferta in ofertas:
        table.add_row(
            oferta.titulo[:80],
            oferta.empresa or "-",
            oferta.ubicacion or "-",
            oferta.fuente,
            f"{oferta.salario_min or 'N/D'} {oferta.moneda or ''}",
            (oferta.url or "-")[:90],
        )
    console.print(table)


@app.callback()
def main() -> None:
    """Configura el logger al iniciar la app."""
    configure_logger()


@app.command()
def buscar(
    ruta_config: Path = typer.Option(Path("config/default_config.yaml"), help="Ruta del archivo de configuración"),
    enviar_correo: bool = typer.Option(True, "--enviar-correo", "--no-enviar-correo", help="Enviar correo con los resultados"),
) -> None:
    """Ejecuta la búsqueda inmediata."""
    config = _cargar_config(ruta_config)
    if not enviar_correo:
        config = replace(
            config,
            notificaciones=replace(config.notificaciones, enviar_correo=False),
        )

    service = JobSearchService(config)
    ofertas = service.ejecutar_busqueda()
    if enviar_correo:
        service.enviar_resultados(ofertas)
    _mostrar_resultados(ofertas)


@app.command()
def programar(
    ruta_config: Path = typer.Option(Path("config/default_config.yaml"), help="Ruta del archivo de configuración"),
) -> None:
    """Arranca el scheduler que ejecuta la búsqueda diariamente a la hora configurada."""
    config = _cargar_config(ruta_config)
    service = JobSearchService(config)
    console.print(
        "[green]Scheduler iniciado. Presiona Ctrl+C para detenerlo.[/green]"
    )
    configurar_scheduler(config, service)


@app.command("enviar-correo")
def enviar_correo_cmd(
    ruta_config: Path = typer.Option(Path("config/default_config.yaml"), help="Ruta del archivo de configuración"),
) -> None:
    """Fuerza el envío de correo con una búsqueda fresca."""
    config = _cargar_config(ruta_config)
    service = JobSearchService(config)
    ofertas = service.ejecutar_busqueda()
    service.enviar_resultados(ofertas)
    console.print(f"Se mandó el correo con {len(ofertas)} ofertas")


@app.command("health-check")
def health_check_cmd(
    ruta_config: Path = typer.Option(DEFAULT_CONFIG, help="Ruta del archivo de configuración"),
) -> None:
    """Verifica el estado de salud de todos los conectores."""
    from .core.health import HealthChecker
    
    config = _cargar_config(ruta_config)
    checker = HealthChecker(config)
    
    console.print("[cyan]Ejecutando health check de conectores...[/cyan]\n")
    reporte = checker.verificar_todos()
    
    # Mostrar resultados
    for conn in reporte.conectores:
        if conn.funcionando:
            console.print(f"  [green]✅ {conn.nombre}[/green]: {conn.ofertas_encontradas} ofertas ({conn.tiempo_respuesta_ms:.0f}ms)")
        else:
            console.print(f"  [red]❌ {conn.nombre}[/red]: {conn.error}")
    
    console.print(f"\n[bold]Resumen:[/bold] {reporte.conectores_activos}/{len(reporte.conectores)} conectores activos")
    console.print(f"[bold]Total ofertas:[/bold] {reporte.total_ofertas}")
    
    # Alertar si hay conectores fallidos
    fallidos = checker.alertar_conectores_fallidos(reporte)
    if fallidos:
        console.print(f"\n[yellow]⚠️ Conectores que requieren atención: {', '.join(fallidos)}[/yellow]")


@app.command("servidor")
def servidor_cmd(
    host: str = typer.Option(DEFAULT_HOST, help="Host para el servidor"),
    puerto: int = typer.Option(DEFAULT_PORT, help="Puerto para el servidor"),
    reload: bool = typer.Option(False, help="Recargar automáticamente en cambios (desarrollo)"),
) -> None:
    """Inicia el servidor API REST con interfaz web."""
    try:
        import uvicorn
    except ImportError:
        console.print("[red]Error: uvicorn no está instalado.[/red]")
        console.print("Instala con: pip install uvicorn[standard]")
        raise typer.Exit(1)
    
    console.print(f"[green]Iniciando servidor en http://{host}:{puerto}[/green]")
    console.print(f"[cyan]Documentación API: http://{host}:{puerto}/api/docs[/cyan]")
    console.print(f"[cyan]PIN por defecto: 1234 (cambiar con variable APP_PIN)[/cyan]")
    console.print("[yellow]Presiona Ctrl+C para detener[/yellow]\n")
    
    uvicorn.run(
        "src.api.main:app",
        host=host,
        port=puerto,
        reload=reload,
    )


@app.command("metricas")
def metricas_cmd(
    dias: int = typer.Option(7, help="Días a mostrar"),
) -> None:
    """Muestra métricas de rendimiento de los conectores."""
    from .core.metrics import MetricsCollector
    
    collector = MetricsCollector()
    
    # Tasa de éxito
    console.print("\n[bold cyan]📊 Tasa de éxito por conector[/bold cyan]")
    tasas = collector.obtener_tasa_exito_por_conector(dias)
    if tasas:
        for conector, tasa in tasas.items():
            color = "green" if tasa >= 80 else "yellow" if tasa >= 50 else "red"
            console.print(f"  [{color}]{conector}: {tasa}%[/{color}]")
    else:
        console.print("  [dim]Sin datos disponibles[/dim]")
    
    # Tiempo promedio
    console.print("\n[bold cyan]⏱️ Tiempo promedio de ejecución[/bold cyan]")
    tiempos = collector.obtener_promedio_duracion(dias)
    if tiempos:
        for conector, tiempo in tiempos.items():
            console.print(f"  {conector}: {tiempo:.0f}ms")
    else:
        console.print("  [dim]Sin datos disponibles[/dim]")
    
    # Últimas métricas
    console.print("\n[bold cyan]📋 Últimas 5 ejecuciones[/bold cyan]")
    recientes = collector.obtener_metricas_recientes(5)
    if recientes:
        for m in recientes:
            estado = "[green]✅[/green]" if m.exitoso else "[red]❌[/red]"
            console.print(
                f"  {estado} {m.conector}: {m.ofertas_encontradas} ofertas "
                f"({m.duracion_ms:.0f}ms) - {m.timestamp.strftime('%Y-%m-%d %H:%M')}"
            )
    else:
        console.print("  [dim]Sin métricas registradas[/dim]")


@app.command("reparsear")
def reparsear_cmd(
    fuente: Optional[str] = typer.Option(None, help="Reparsear solo una fuente específica"),
) -> None:
    """Reparsea ofertas usando el HTML raw almacenado."""
    console.print("[yellow]⚠️ Función de reparseo en desarrollo[/yellow]")
    console.print("Esta función permitirá re-extraer datos de ofertas")
    console.print("cuando los selectores de una fuente cambien.")


@app.command("dev")
def dev_cmd(
    all_services: bool = typer.Option(False, "--all", "-a", help="Inicia todos los servicios (API + Dashboard + Frontend)"),
    api: bool = typer.Option(False, "--api", help="Inicia el servidor API FastAPI"),
    dashboard: bool = typer.Option(False, "--dashboard", "-d", help="Inicia el dashboard Streamlit"),
    frontend: bool = typer.Option(False, "--frontend", "-f", help="Inicia el frontend Angular"),
    no_api: bool = typer.Option(False, "--no-api", help="Excluye API cuando se usa --all"),
    no_dashboard: bool = typer.Option(False, "--no-dashboard", help="Excluye Dashboard cuando se usa --all"),
    no_frontend: bool = typer.Option(False, "--no-frontend", help="Excluye Frontend cuando se usa --all"),
) -> None:
    """
    Inicia el entorno de desarrollo con múltiples servicios.
    
    Ejemplos:
        python run.py dev --all              # Todos los servicios
        python run.py dev --api --dashboard  # Solo API y Dashboard
        python run.py dev --all --no-frontend  # Todo excepto frontend
    """
    from .launcher import launch_dev_server
    
    # Determinar qué servicios iniciar
    if all_services:
        start_api = not no_api
        start_dashboard = not no_dashboard
        start_frontend = not no_frontend
    else:
        # Si no se especificó ninguno, mostrar ayuda
        if not (api or dashboard or frontend):
            console.print("[yellow]Especifica qué servicios iniciar:[/yellow]")
            console.print("  --all, -a      Todos los servicios")
            console.print("  --api          Solo API FastAPI (puerto 8000)")
            console.print("  --dashboard, -d  Solo Dashboard Streamlit (puerto 8501)")
            console.print("  --frontend, -f   Solo Frontend Angular (puerto 4200)")
            console.print("\n[cyan]Ejemplo: python run.py dev --all[/cyan]")
            raise typer.Exit(0)
        
        start_api = api
        start_dashboard = dashboard
        start_frontend = frontend
    
    # Mostrar configuración
    services = []
    if start_api:
        services.append("API")
    if start_dashboard:
        services.append("Dashboard")
    if start_frontend:
        services.append("Frontend")
    
    console.print(f"\n[bold cyan]🔧 Modo desarrollo - Servicios: {', '.join(services)}[/bold cyan]\n")
    
    # Lanzar servicios
    launch_dev_server(
        project_root=Path.cwd(),
        api=start_api,
        dashboard=start_dashboard,
        frontend=start_frontend,
    )


if __name__ == "__main__":
    app()
