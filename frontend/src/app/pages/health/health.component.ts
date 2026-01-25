import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HealthService, HealthResponse, ConectorHealth } from '../../services/health.service';

@Component({
  selector: 'app-health',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="container">
      <header class="page-header">
        <h1>
          <span class="material-icons">health_and_safety</span>
          Estado de Conectores
        </h1>
        <div class="header-actions">
          <button 
            class="btn btn-primary" 
            (click)="verificarHealth()"
            [disabled]="loading()">
            <span class="spinner" *ngIf="loading()"></span>
            <span class="material-icons" *ngIf="!loading()">refresh</span>
            {{ loading() ? 'Verificando...' : 'Verificar Estado' }}
          </button>
        </div>
      </header>

      <!-- Stats generales -->
      <div class="stats-grid" *ngIf="health()">
        <div class="stat-card">
          <div class="stat-icon success">
            <span class="material-icons">check_circle</span>
          </div>
          <div class="stat-content">
            <span class="stat-value">{{ health()!.conectores_activos }}</span>
            <span class="stat-label">Conectores Activos</span>
          </div>
        </div>
        
        <div class="stat-card">
          <div class="stat-icon info">
            <span class="material-icons">dns</span>
          </div>
          <div class="stat-content">
            <span class="stat-value">{{ health()!.total_conectores }}</span>
            <span class="stat-label">Total Conectores</span>
          </div>
        </div>
        
        <div class="stat-card">
          <div class="stat-icon primary">
            <span class="material-icons">work</span>
          </div>
          <div class="stat-content">
            <span class="stat-value">{{ health()!.total_ofertas }}</span>
            <span class="stat-label">Ofertas Encontradas</span>
          </div>
        </div>
        
        <div class="stat-card">
          <div class="stat-icon warning">
            <span class="material-icons">schedule</span>
          </div>
          <div class="stat-content">
            <span class="stat-value">{{ formatTimestamp(health()!.timestamp) }}</span>
            <span class="stat-label">Última Verificación</span>
          </div>
        </div>
      </div>

      <!-- Loading -->
      <div class="loading-container" *ngIf="loading() && !health()">
        <span class="spinner"></span>
        <span>Verificando conectores...</span>
      </div>

      <!-- Lista de conectores -->
      <div class="connectors-grid" *ngIf="health()">
        <div 
          class="connector-card" 
          *ngFor="let conn of health()!.conectores"
          [class.active]="conn.funcionando"
          [class.error]="!conn.funcionando">
          
          <div class="connector-header">
            <span class="connector-status">
              <span class="material-icons" *ngIf="conn.funcionando">check_circle</span>
              <span class="material-icons" *ngIf="!conn.funcionando">error</span>
            </span>
            <h3>{{ conn.nombre }}</h3>
          </div>
          
          <div class="connector-body">
            <div class="connector-stat" *ngIf="conn.funcionando">
              <span class="label">Ofertas:</span>
              <span class="value">{{ conn.ofertas_encontradas }}</span>
            </div>
            
            <div class="connector-stat" *ngIf="conn.funcionando">
              <span class="label">Tiempo:</span>
              <span class="value">{{ conn.tiempo_respuesta_ms | number:'1.0-0' }} ms</span>
            </div>
            
            <div class="connector-error" *ngIf="!conn.funcionando && conn.error">
              <span class="material-icons">warning</span>
              <span>{{ conn.error }}</span>
            </div>
          </div>
          
          <div class="connector-footer">
            <span class="badge" [class.badge-success]="conn.funcionando" [class.badge-error]="!conn.funcionando">
              {{ conn.funcionando ? 'Activo' : 'Error' }}
            </span>
          </div>
        </div>
      </div>

      <!-- Mensaje si no hay datos -->
      <div class="card empty-state" *ngIf="!loading() && !health()">
        <span class="material-icons">info</span>
        <p>Cargando estado de conectores...</p>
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
    
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }
    
    .stat-card {
      background: white;
      border-radius: 8px;
      padding: 20px;
      display: flex;
      align-items: center;
      gap: 16px;
      box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .stat-icon {
      width: 48px;
      height: 48px;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    
    .stat-icon.success { background: #e8f5e9; color: #2e7d32; }
    .stat-icon.info { background: #e3f2fd; color: #1565c0; }
    .stat-icon.primary { background: #e8eaf6; color: #3f51b5; }
    .stat-icon.warning { background: #fff3e0; color: #ef6c00; }
    
    .stat-content {
      display: flex;
      flex-direction: column;
    }
    
    .stat-value {
      font-size: 24px;
      font-weight: 500;
    }
    
    .stat-label {
      font-size: 13px;
      color: var(--text-secondary);
    }
    
    .loading-container {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      padding: 48px;
      color: var(--text-secondary);
    }
    
    .connectors-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
      gap: 16px;
    }
    
    .connector-card {
      background: white;
      border-radius: 8px;
      box-shadow: 0 2px 4px rgba(0,0,0,0.1);
      overflow: hidden;
      border-left: 4px solid #ddd;
      transition: all 0.2s;
    }
    
    .connector-card.active {
      border-left-color: var(--success-color);
    }
    
    .connector-card.error {
      border-left-color: var(--error-color);
    }
    
    .connector-header {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 16px;
      background: #fafafa;
    }
    
    .connector-status .material-icons {
      font-size: 24px;
    }
    
    .connector-card.active .connector-status { color: var(--success-color); }
    .connector-card.error .connector-status { color: var(--error-color); }
    
    .connector-header h3 {
      font-size: 16px;
      font-weight: 500;
      text-transform: capitalize;
    }
    
    .connector-body {
      padding: 16px;
    }
    
    .connector-stat {
      display: flex;
      justify-content: space-between;
      margin-bottom: 8px;
    }
    
    .connector-stat .label {
      color: var(--text-secondary);
    }
    
    .connector-stat .value {
      font-weight: 500;
    }
    
    .connector-error {
      display: flex;
      align-items: flex-start;
      gap: 8px;
      color: var(--error-color);
      font-size: 13px;
    }
    
    .connector-error .material-icons {
      font-size: 18px;
      flex-shrink: 0;
    }
    
    .connector-footer {
      padding: 12px 16px;
      border-top: 1px solid #eee;
    }
    
    .empty-state {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 48px;
      color: var(--text-secondary);
    }
    
    .empty-state .material-icons {
      font-size: 48px;
      opacity: 0.5;
      margin-bottom: 16px;
    }
  `],
})
export class HealthComponent implements OnInit {
  health = signal<HealthResponse | null>(null);
  loading = signal(false);

  constructor(private healthService: HealthService) {}

  ngOnInit(): void {
    // Cargar estado automáticamente al iniciar
    this.verificarHealth();
  }

  verificarHealth(): void {
    this.loading.set(true);
    
    this.healthService.getHealth().subscribe({
      next: (response) => {
        this.health.set(response);
        this.loading.set(false);
      },
      error: (err) => {
        console.error('Error verificando health:', err);
        this.loading.set(false);
      },
    });
  }

  formatTimestamp(timestamp: string): string {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('es-MX', {
      hour: '2-digit',
      minute: '2-digit',
    });
  }
}
