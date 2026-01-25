"""
Script principal para ejecutar el buscador de ofertas de empleo.

Uso:
    python run.py                  # Muestra ayuda de todos los comandos
    python run.py dev --all        # Inicia todos los servicios (API + Dashboard + Frontend)
    python run.py dev --api        # Solo API FastAPI
    python run.py buscar           # Ejecuta búsqueda inmediata
    python run.py servidor         # Solo servidor API (modo legacy)
"""
import sys
from src.cli import app

if __name__ == "__main__":
    # Si no hay argumentos, mostrar mensaje de ayuda rápida y ejecutar --help
    if len(sys.argv) == 1:
        from rich.console import Console
        from rich.panel import Panel
        
        console = Console()
        console.print(Panel(
            "[bold cyan]🔍 Buscador de Ofertas de Empleo - Mantenimiento México[/bold cyan]\n\n"
            "[green]Comandos principales:[/green]\n"
            "  [cyan]python run.py dev --all[/cyan]     → Inicia API + Dashboard + Frontend\n"
            "  [cyan]python run.py buscar[/cyan]        → Ejecuta búsqueda de ofertas\n"
            "  [cyan]python run.py servidor[/cyan]      → Solo API REST\n\n"
            "[yellow]Para ver todos los comandos:[/yellow] python run.py --help",
            title="[bold]Inicio Rápido[/bold]",
            border_style="cyan"
        ))
        sys.exit(0)
    
    app()
