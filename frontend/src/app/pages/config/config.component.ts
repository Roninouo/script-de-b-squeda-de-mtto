import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HealthService, ConfigResponse, Estadisticas } from '../../services/health.service';

@Component({
  selector: 'app-config',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="container">
      <header class="page-header">
        <h1>
          <span class="material-icons">settings</span>
          Configuración
        </h1>
      </header>

      <!-- Loading -->
      <div class="loading-container" *ngIf="loading()">
        <span class="spinner"></span>
        <span>Cargando configuración...</span>
      </div>

      <div class="config-grid" *ngIf="!loading() && config()">
        <!-- Palabras clave -->
        <div class="card config-card">
          <h3>
            <span class="material-icons">label</span>
            Palabras Clave
          </h3>
          <div class="tags-container">
            <span class="tag" *ngFor="let kw of config()!.palabras_clave_incluir">
              {{ kw }}
            </span>
          </div>
          <p class="config-note" *ngIf="config()!.palabras_clave_excluir.length > 0">
            <strong>Excluir:</strong> {{ config()!.palabras_clave_excluir.join(', ') }}
          </p>
        </div>

        <!-- Ubicaciones -->
        <div class="card config-card">
          <h3>
            <span class="material-icons">location_on</span>
            Ubicaciones
          </h3>
          <div class="tags-container">
            <span class="tag tag-location" *ngFor="let loc of config()!.ubicaciones">
              {{ loc }}
            </span>
          </div>
        </div>

        <!-- Salario -->
        <div class="card config-card">
          <h3>
            <span class="material-icons">payments</span>
            Salario Mínimo
          </h3>
          <div class="config-value-large">
            {{ config()!.salario_minimo | number:'1.0-0' }} {{ config()!.moneda }}
          </div>
        </div>

        <!-- Plataformas -->
        <div class="card config-card">
          <h3>
            <span class="material-icons">dns</span>
            Plataformas Activas
          </h3>
          <div class="platforms-list">
            <div class="platform-item" *ngFor="let plat of config()!.plataformas_activas">
              <span class="material-icons">check_circle</span>
              <span>{{ plat }}</span>
            </div>
          </div>
        </div>

        <!-- Límite -->
        <div class="card config-card">
          <h3>
            <span class="material-icons">tune</span>
            Límites
          </h3>
          <div class="config-item">
            <span class="label">Ofertas por fuente:</span>
            <span class="value">{{ config()!.limite_por_fuente }}</span>
          </div>
        </div>

        <!-- Horario -->
        <div class="card config-card">
          <h3>
            <span class="material-icons">schedule</span>
            Horario Programado
          </h3>
          <div class="config-value-large">
            {{ config()!.hora_programada }}
          </div>
          <p class="config-note">Búsqueda automática diaria</p>
        </div>
      </div>

      <!-- Estadísticas -->
      <div class="section" *ngIf="stats()">
        <h2>
          <span class="material-icons">analytics</span>
          Estadísticas
        </h2>
        
        <div class="stats-grid">
          <div class="stat-item">
            <span class="stat-value">{{ stats()!.total_ofertas | number }}</span>
            <span class="stat-label">Total Ofertas</span>
          </div>
          <div class="stat-item">
            <span class="stat-value">{{ stats()!.ofertas_ultima_semana | number }}</span>
            <span class="stat-label">Última Semana</span>
          </div>
          <div class="stat-item">
            <span class="stat-value">
              {{ stats()!.promedio_salario_min ? (stats()!.promedio_salario_min | number:'1.0-0') : 'N/D' }}
            </span>
            <span class="stat-label">Salario Promedio</span>
          </div>
          <div class="stat-item">
            <span class="stat-value">{{ stats()!.conectores_activos }}</span>
            <span class="stat-label">Conectores Activos</span>
          </div>
        </div>

        <!-- Ofertas por fuente -->
        <div class="card" *ngIf="stats()!.ofertas_por_fuente">
          <h3>Ofertas por Fuente</h3>
          <div class="source-bars">
            <div class="source-bar" *ngFor="let item of getOfertasPorFuente()">
              <span class="source-name">{{ item.fuente }}</span>
              <div class="bar-container">
                <div class="bar" [style.width.%]="item.porcentaje"></div>
              </div>
              <span class="source-count">{{ item.cantidad }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Nota de edición -->
      <div class="card info-card">
        <span class="material-icons">info</span>
        <div>
          <strong>Nota:</strong> Para modificar la configuración, edita el archivo 
          <code>config/default_config.yaml</code> y reinicia el servidor.
        </div>
      </div>
    </div>
  `,
  styles: [`
    .page-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 24px;
    }
    
    .page-header h1 {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 24px;
      font-weight: 500;
    }
    
    .loading-container {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      padding: 48px;
      color: var(--text-secondary);
    }
    
    .config-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
      gap: 16px;
      margin-bottom: 32px;
    }
    
    .config-card h3 {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 16px;
      font-weight: 500;
      margin-bottom: 16px;
      color: var(--text-primary);
    }
    
    .config-card h3 .material-icons {
      color: var(--primary-color);
    }
    
    .tags-container {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    
    .tag {
      background: #e3f2fd;
      color: #1565c0;
      padding: 4px 12px;
      border-radius: 16px;
      font-size: 13px;
    }
    
    .tag-location {
      background: #e8f5e9;
      color: #2e7d32;
    }
    
    .config-note {
      margin-top: 12px;
      font-size: 13px;
      color: var(--text-secondary);
    }
    
    .config-value-large {
      font-size: 28px;
      font-weight: 500;
      color: var(--primary-color);
    }
    
    .platforms-list {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    
    .platform-item {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    
    .platform-item .material-icons {
      color: var(--success-color);
      font-size: 18px;
    }
    
    .config-item {
      display: flex;
      justify-content: space-between;
      padding: 8px 0;
    }
    
    .config-item .label {
      color: var(--text-secondary);
    }
    
    .config-item .value {
      font-weight: 500;
    }
    
    .section {
      margin-bottom: 32px;
    }
    
    .section h2 {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 20px;
      font-weight: 500;
      margin-bottom: 16px;
    }
    
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 16px;
      margin-bottom: 16px;
    }
    
    .stat-item {
      background: white;
      padding: 20px;
      border-radius: 8px;
      text-align: center;
      box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .stat-item .stat-value {
      display: block;
      font-size: 28px;
      font-weight: 500;
      color: var(--primary-color);
    }
    
    .stat-item .stat-label {
      font-size: 13px;
      color: var(--text-secondary);
    }
    
    .source-bars {
      display: flex;
      flex-direction: column;
      gap: 12px;
      padding-top: 8px;
    }
    
    .source-bar {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    
    .source-name {
      width: 100px;
      font-size: 13px;
      text-transform: capitalize;
    }
    
    .bar-container {
      flex: 1;
      height: 20px;
      background: #f5f5f5;
      border-radius: 4px;
      overflow: hidden;
    }
    
    .bar {
      height: 100%;
      background: var(--primary-color);
      border-radius: 4px;
      transition: width 0.3s ease;
    }
    
    .source-count {
      width: 50px;
      text-align: right;
      font-weight: 500;
    }
    
    .info-card {
      display: flex;
      align-items: flex-start;
      gap: 12px;
      background: #fff3e0;
      border-left: 4px solid #ff9800;
    }
    
    .info-card .material-icons {
      color: #ff9800;
    }
    
    .info-card code {
      background: rgba(0,0,0,0.1);
      padding: 2px 6px;
      border-radius: 4px;
      font-family: monospace;
    }
  `],
})
export class ConfigComponent implements OnInit {
  config = signal<ConfigResponse | null>(null);
  stats = signal<Estadisticas | null>(null);
  loading = signal(true);

  constructor(private healthService: HealthService) {}

  ngOnInit(): void {
    this.cargarDatos();
  }

  cargarDatos(): void {
    this.loading.set(true);
    
    // Cargar config y stats en paralelo
    this.healthService.getConfig().subscribe({
      next: (config) => {
        this.config.set(config);
        this.loading.set(false);
      },
      error: (err) => {
        console.error('Error cargando config:', err);
        this.loading.set(false);
      },
    });
    
    this.healthService.getEstadisticas().subscribe({
      next: (stats) => this.stats.set(stats),
      error: (err) => console.error('Error cargando stats:', err),
    });
  }

  getOfertasPorFuente(): Array<{ fuente: string; cantidad: number; porcentaje: number }> {
    const ofertas = this.stats()?.ofertas_por_fuente;
    if (!ofertas) return [];
    
    const total = Object.values(ofertas).reduce((a, b) => a + b, 0);
    
    return Object.entries(ofertas)
      .map(([fuente, cantidad]) => ({
        fuente,
        cantidad,
        porcentaje: total > 0 ? (cantidad / total) * 100 : 0,
      }))
      .sort((a, b) => b.cantidad - a.cantidad);
  }
}
