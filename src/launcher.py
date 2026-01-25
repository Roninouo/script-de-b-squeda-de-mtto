"""
Lanzador de servicios múltiples para desarrollo.

Gestiona el inicio simultáneo de:
- API FastAPI (uvicorn)
- Dashboard Streamlit
- Frontend Angular
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


class ServiceType(Enum):
    """Tipos de servicios disponibles."""
    API = "api"
    DASHBOARD = "dashboard"
    FRONTEND = "frontend"


@dataclass
class ServiceConfig:
    """Configuración de un servicio."""
    name: str
    command: list[str]
    port: int
    color: str
    prefix: str
    cwd: Optional[Path] = None
    env: Optional[dict] = None
    check_path: Optional[Path] = None  # Ruta a verificar antes de iniciar


@dataclass
class ServiceProcess:
    """Proceso de un servicio en ejecución."""
    config: ServiceConfig
    process: subprocess.Popen
    started_at: float


class ServiceLauncher:
    """Orquestador de servicios para desarrollo."""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.processes: dict[str, ServiceProcess] = {}
        self._shutdown_event = threading.Event()
        self._setup_signal_handlers()
    
    def _setup_signal_handlers(self) -> None:
        """Configura manejadores de señales para shutdown limpio."""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum: int, frame) -> None:
        """Maneja señales de terminación."""
        console.print("\n[yellow]🛑 Deteniendo servicios...[/yellow]")
        self._shutdown_event.set()
        self.stop_all()
    
    def get_service_configs(self) -> dict[ServiceType, ServiceConfig]:
        """Retorna configuraciones de todos los servicios."""
        python_exe = sys.executable
        
        return {
            ServiceType.API: ServiceConfig(
                name="FastAPI Backend",
                command=[python_exe, "-m", "uvicorn", "src.api.main:app", 
                        "--host", "127.0.0.1", "--port", "8000"],
                port=8000,
                color="green",
                prefix="API",
                cwd=self.project_root,
            ),
            ServiceType.DASHBOARD: ServiceConfig(
                name="Streamlit Dashboard",
                command=[python_exe, "-m", "streamlit", "run", "dashboard.py",
                        "--server.port", "8501", "--server.headless", "true"],
                port=8501,
                color="blue",
                prefix="DASH",
                cwd=self.project_root,
            ),
            ServiceType.FRONTEND: ServiceConfig(
                name="Angular Frontend",
                command=["npm", "start"],
                port=4200,
                color="cyan",
                prefix="UI",
                cwd=self.project_root / "frontend",
                check_path=self.project_root / "frontend" / "node_modules",
            ),
        }
    
    def check_prerequisites(self, service_type: ServiceType) -> tuple[bool, str]:
        """
        Verifica prerequisitos de un servicio.
        
        Returns:
            (ok, mensaje): True si está listo, False con mensaje de error
        """
        configs = self.get_service_configs()
        config = configs[service_type]
        
        if service_type == ServiceType.FRONTEND:
            node_modules = config.check_path
            if not node_modules or not node_modules.exists():
                return False, "node_modules no encontrado"
        
        return True, "OK"
    
    def install_frontend_deps(self) -> bool:
        """Instala dependencias del frontend si es necesario."""
        frontend_dir = self.project_root / "frontend"
        node_modules = frontend_dir / "node_modules"
        
        if node_modules.exists():
            return True
        
        console.print("[yellow]⚠️  node_modules no encontrado en frontend/[/yellow]")
        console.print("[cyan]📦 Instalando dependencias de Angular...[/cyan]")
        
        try:
            result = subprocess.run(
                ["npm", "install"],
                cwd=frontend_dir,
                capture_output=False,
                shell=True,  # Necesario en Windows para encontrar npm
            )
            if result.returncode == 0:
                console.print("[green]✅ Dependencias instaladas correctamente[/green]")
                return True
            else:
                console.print("[red]❌ Error instalando dependencias[/red]")
                return False
        except FileNotFoundError:
            console.print("[red]❌ npm no encontrado. Instala Node.js[/red]")
            return False
        except Exception as e:
            console.print(f"[red]❌ Error: {e}[/red]")
            return False
    
    def _stream_output(self, process: subprocess.Popen, config: ServiceConfig) -> None:
        """Lee y muestra output del proceso con prefijo coloreado."""
        prefix = f"[{config.color}][{config.prefix}][/{config.color}]"
        
        try:
            for line in iter(process.stdout.readline, b''):
                if self._shutdown_event.is_set():
                    break
                try:
                    text = line.decode('utf-8', errors='replace').rstrip()
                    if text:
                        console.print(f"{prefix} {text}")
                except Exception:
                    pass
        except Exception:
            pass
    
    def start_service(self, service_type: ServiceType) -> bool:
        """Inicia un servicio individual."""
        configs = self.get_service_configs()
        config = configs[service_type]
        
        # Verificar prerequisitos
        if service_type == ServiceType.FRONTEND:
            ok, msg = self.check_prerequisites(service_type)
            if not ok:
                if not self.install_frontend_deps():
                    console.print(f"[red]❌ No se puede iniciar {config.name}: {msg}[/red]")
                    return False
        
        console.print(f"[{config.color}]🚀 Iniciando {config.name} en puerto {config.port}...[/{config.color}]")
        
        try:
            # Preparar entorno
            env = os.environ.copy()
            if config.env:
                env.update(config.env)
            
            # Configurar creationflags para Windows
            creationflags = 0
            if sys.platform == "win32":
                creationflags = subprocess.CREATE_NEW_PROCESS_GROUP
            
            process = subprocess.Popen(
                config.command,
                cwd=config.cwd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                shell=(sys.platform == "win32" and service_type == ServiceType.FRONTEND),
                creationflags=creationflags,
            )
            
            self.processes[service_type.value] = ServiceProcess(
                config=config,
                process=process,
                started_at=time.time(),
            )
            
            # Iniciar thread para leer output
            thread = threading.Thread(
                target=self._stream_output,
                args=(process, config),
                daemon=True,
            )
            thread.start()
            
            return True
            
        except FileNotFoundError as e:
            console.print(f"[red]❌ Comando no encontrado para {config.name}: {e}[/red]")
            return False
        except Exception as e:
            console.print(f"[red]❌ Error iniciando {config.name}: {e}[/red]")
            return False
    
    def stop_service(self, service_type: ServiceType) -> None:
        """Detiene un servicio."""
        key = service_type.value
        if key not in self.processes:
            return
        
        sp = self.processes[key]
        console.print(f"[yellow]Deteniendo {sp.config.name}...[/yellow]")
        
        try:
            if sys.platform == "win32":
                sp.process.terminate()
            else:
                os.killpg(os.getpgid(sp.process.pid), signal.SIGTERM)
            
            sp.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            sp.process.kill()
        except Exception:
            pass
        
        del self.processes[key]
    
    def stop_all(self) -> None:
        """Detiene todos los servicios."""
        for service_type in list(ServiceType):
            if service_type.value in self.processes:
                self.stop_service(service_type)
        
        console.print("[green]✅ Todos los servicios detenidos[/green]")
    
    def show_status_panel(self, services: list[ServiceType]) -> None:
        """Muestra panel con URLs de los servicios."""
        table = Table(show_header=True, header_style="bold white")
        table.add_column("Servicio", style="cyan")
        table.add_column("URL", style="green")
        table.add_column("Estado")
        
        configs = self.get_service_configs()
        for svc in services:
            config = configs[svc]
            url = f"http://localhost:{config.port}"
            if svc == ServiceType.API:
                url += "/api/docs"
            table.add_row(config.name, url, "[green]●[/green] Iniciando...")
        
        panel = Panel(
            table,
            title="[bold]🚀 Servicios en Desarrollo[/bold]",
            border_style="cyan",
        )
        console.print(panel)
        console.print("\n[yellow]Presiona Ctrl+C para detener todos los servicios[/yellow]\n")
    
    def launch(
        self,
        api: bool = True,
        dashboard: bool = True,
        frontend: bool = True,
    ) -> None:
        """
        Lanza los servicios seleccionados.
        
        Args:
            api: Iniciar API FastAPI
            dashboard: Iniciar Dashboard Streamlit
            frontend: Iniciar Frontend Angular
        """
        services_to_start: list[ServiceType] = []
        
        if api:
            services_to_start.append(ServiceType.API)
        if dashboard:
            services_to_start.append(ServiceType.DASHBOARD)
        if frontend:
            services_to_start.append(ServiceType.FRONTEND)
        
        if not services_to_start:
            console.print("[yellow]⚠️ No se seleccionó ningún servicio[/yellow]")
            return
        
        # Mostrar panel de servicios
        self.show_status_panel(services_to_start)
        
        # Iniciar servicios con delay entre cada uno
        for i, service_type in enumerate(services_to_start):
            if not self.start_service(service_type):
                console.print(f"[red]Error iniciando {service_type.value}, continuando...[/red]")
            
            # Pequeño delay entre servicios
            if i < len(services_to_start) - 1:
                time.sleep(1)
        
        # Mantener vivo hasta Ctrl+C
        try:
            while not self._shutdown_event.is_set():
                # Verificar que los procesos sigan vivos
                for key, sp in list(self.processes.items()):
                    if sp.process.poll() is not None:
                        console.print(f"[red]⚠️ {sp.config.name} se detuvo inesperadamente[/red]")
                        del self.processes[key]
                
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            self.stop_all()


def launch_dev_server(
    project_root: Path,
    api: bool = True,
    dashboard: bool = True,
    frontend: bool = True,
) -> None:
    """
    Función helper para lanzar el servidor de desarrollo.
    
    Args:
        project_root: Ruta raíz del proyecto
        api: Iniciar API
        dashboard: Iniciar Dashboard
        frontend: Iniciar Frontend
    """
    launcher = ServiceLauncher(project_root)
    launcher.launch(api=api, dashboard=dashboard, frontend=frontend)
