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
    ruta_config: Path = typer.Option(Path("config/default_config.yaml"), help="Ruta del archivo de configuración"),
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


if __name__ == "__main__":
    app()
