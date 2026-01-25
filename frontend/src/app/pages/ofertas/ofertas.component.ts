import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { OfertasService, Oferta, FiltrosOfertas } from '../../services/ofertas.service';

@Component({
  selector: 'app-ofertas',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="container">
      <header class="page-header">
        <h1>
          <span class="material-icons">list</span>
          Ofertas de Trabajo
        </h1>
        <div class="header-actions">
          <button 
            class="btn btn-primary" 
            (click)="ejecutarBusqueda()"
            [disabled]="buscando()">
            <span class="spinner" *ngIf="buscando()"></span>
            <span class="material-icons" *ngIf="!buscando()">search</span>
            {{ buscando() ? 'Buscando...' : 'Nueva Búsqueda' }}
          </button>
        </div>
      </header>

      <!-- Filtros -->
      <div class="card filters-card">
        <div class="filters-row">
          <div class="filter-group">
            <label>Buscar</label>
            <input 
              type="text" 
              [(ngModel)]="filtros.busqueda"
              placeholder="Título o empresa..."
              (keyup.enter)="aplicarFiltros()"
            />
          </div>
          
          <div class="filter-group">
            <label>Fuente</label>
            <select [(ngModel)]="filtros.fuente" (change)="aplicarFiltros()">
              <option value="">Todas</option>
              <option *ngFor="let f of fuentes()" [value]="f">{{ f }}</option>
            </select>
          </div>
          
          <div class="filter-group">
            <label>Ubicación</label>
            <input 
              type="text" 
              [(ngModel)]="filtros.ubicacion"
              placeholder="Ciudad o estado..."
              (keyup.enter)="aplicarFiltros()"
            />
          </div>
          
          <div class="filter-group">
            <label>Salario mínimo</label>
            <input 
              type="number" 
              [(ngModel)]="filtros.salario_min"
              placeholder="0"
              (keyup.enter)="aplicarFiltros()"
            />
          </div>
          
          <div class="filter-actions">
            <button class="btn btn-secondary" (click)="aplicarFiltros()">
              <span class="material-icons">filter_list</span>
              Filtrar
            </button>
            <button class="btn btn-secondary" (click)="limpiarFiltros()">
              <span class="material-icons">clear</span>
            </button>
          </div>
        </div>
      </div>

      <!-- Mensaje de búsqueda -->
      <div class="alert alert-success" *ngIf="mensajeBusqueda()">
        <span class="material-icons">check_circle</span>
        {{ mensajeBusqueda() }}
      </div>

      <!-- Stats -->
      <div class="stats-bar">
        <span>{{ total() }} ofertas encontradas</span>
        <span class="separator">|</span>
        <span>Página {{ pagina() }} de {{ totalPaginas() }}</span>
      </div>

      <!-- Loading -->
      <div class="loading-container" *ngIf="loading()">
        <span class="spinner"></span>
        <span>Cargando ofertas...</span>
      </div>

      <!-- Tabla de ofertas -->
      <div class="card table-card" *ngIf="!loading()">
        <table>
          <thead>
            <tr>
              <th>Título</th>
              <th>Empresa</th>
              <th>Ubicación</th>
              <th>Salario</th>
              <th>Fuente</th>
              <th>Publicado</th>
              <th>Capturado</th>
              <th>Acción</th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let oferta of ofertas()">
              <td class="titulo-cell">
                <strong>{{ oferta.titulo }}</strong>
              </td>
              <td>{{ oferta.empresa || '-' }}</td>
              <td>{{ oferta.ubicacion || '-' }}</td>
              <td>
                <span *ngIf="oferta.salario_min">
                  {{ oferta.salario_min | number:'1.0-0' }} 
                  <span *ngIf="oferta.salario_max">- {{ oferta.salario_max | number:'1.0-0' }}</span>
                  {{ oferta.moneda || 'MXN' }}
                </span>
                <span *ngIf="!oferta.salario_min" class="text-muted">N/D</span>
              </td>
              <td>
                <span class="badge" [class]="'badge-' + oferta.fuente">
                  {{ oferta.fuente }}
                </span>
              </td>
              <td>
                <span *ngIf="oferta.fecha_publicacion" [title]="oferta.fecha_publicacion">
                  {{ formatDateRelative(oferta.fecha_publicacion) }}
                </span>
                <span *ngIf="!oferta.fecha_publicacion" class="text-muted">-</span>
              </td>
              <td>
                <span class="text-muted" [title]="oferta.scraped_at">
                  {{ formatDate(oferta.scraped_at) }}
                </span>
              </td>
              <td>
                <a 
                  [href]="oferta.url" 
                  target="_blank" 
                  class="btn btn-secondary btn-sm"
                  title="Abrir oferta en nueva pestaña">
                  <span class="material-icons">open_in_new</span>
                  Ver
                </a>
              </td>
            </tr>
            <tr *ngIf="ofertas().length === 0">
              <td colspan="8" class="empty-state">
                <span class="material-icons">inbox</span>
                <p>No se encontraron ofertas</p>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Paginación -->
      <div class="pagination" *ngIf="totalPaginas() > 1">
        <button 
          class="btn btn-secondary" 
          [disabled]="pagina() === 1"
          (click)="cambiarPagina(pagina() - 1)">
          <span class="material-icons">chevron_left</span>
          Anterior
        </button>
        
        <div class="page-numbers">
          <button 
            *ngFor="let p of getPaginasVisibles()"
            class="btn"
            [class.btn-primary]="p === pagina()"
            [class.btn-secondary]="p !== pagina()"
            (click)="cambiarPagina(p)">
            {{ p }}
          </button>
        </div>
        
        <button 
          class="btn btn-secondary" 
          [disabled]="pagina() === totalPaginas()"
          (click)="cambiarPagina(pagina() + 1)">
          Siguiente
          <span class="material-icons">chevron_right</span>
        </button>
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
    
    .filters-card {
      margin-bottom: 16px;
    }
    
    .filters-row {
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
      align-items: flex-end;
    }
    
    .filter-group {
      flex: 1;
      min-width: 150px;
    }
    
    .filter-group label {
      display: block;
      margin-bottom: 4px;
      font-size: 12px;
      font-weight: 500;
      color: var(--text-secondary);
    }
    
    .filter-actions {
      display: flex;
      gap: 8px;
    }
    
    .alert {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 12px 16px;
      border-radius: 4px;
      margin-bottom: 16px;
    }
    
    .alert-success {
      background: #e8f5e9;
      color: #2e7d32;
    }
    
    .stats-bar {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 16px;
      font-size: 14px;
      color: var(--text-secondary);
    }
    
    .separator {
      color: #ddd;
    }
    
    .loading-container {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      padding: 48px;
      color: var(--text-secondary);
    }
    
    .table-card {
      overflow-x: auto;
    }
    
    .titulo-cell {
      max-width: 300px;
    }
    
    .titulo-cell strong {
      display: block;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    
    .text-muted {
      color: var(--text-secondary);
    }
    
    .btn-sm {
      padding: 4px 8px;
      font-size: 12px;
    }
    
    .empty-state {
      text-align: center;
      padding: 48px !important;
      color: var(--text-secondary);
    }
    
    .empty-state .material-icons {
      font-size: 48px;
      opacity: 0.5;
    }
    
    .pagination {
      display: flex;
      justify-content: center;
      align-items: center;
      gap: 8px;
      margin-top: 24px;
    }
    
    .page-numbers {
      display: flex;
      gap: 4px;
    }
    
    .badge-indeed { background: #003A9B; color: white; }
    .badge-computrabajo { background: #FF6B00; color: white; }
    .badge-occ { background: #00BCD4; color: white; }
    .badge-bumeran { background: #6B46C1; color: white; }
    .badge-jobrapido { background: #E91E63; color: white; }
    .badge-empleo_gob_mx { background: #006341; color: white; }
    .badge-glassdoor { background: #0CAA41; color: white; }
    
    @media (max-width: 768px) {
      .page-header {
        flex-direction: column;
        gap: 16px;
        align-items: flex-start;
      }
      
      .filters-row {
        flex-direction: column;
      }
      
      .filter-group {
        width: 100%;
      }
    }
  `],
})
export class OfertasComponent implements OnInit {
  ofertas = signal<Oferta[]>([]);
  fuentes = signal<string[]>([]);
  loading = signal(false);
  buscando = signal(false);
  mensajeBusqueda = signal<string | null>(null);
  
  pagina = signal(1);
  porPagina = 20;
  total = signal(0);
  totalPaginas = signal(0);
  
  filtros: FiltrosOfertas = {};

  constructor(private ofertasService: OfertasService) {}

  ngOnInit(): void {
    this.cargarFuentes();
    this.cargarOfertas();
  }

  cargarFuentes(): void {
    this.ofertasService.getFuentes().subscribe({
      next: (fuentes) => this.fuentes.set(fuentes),
      error: (err) => console.error('Error cargando fuentes:', err),
    });
  }

  cargarOfertas(): void {
    this.loading.set(true);
    
    this.ofertasService.getOfertas(this.pagina(), this.porPagina, this.filtros).subscribe({
      next: (response) => {
        this.ofertas.set(response.ofertas);
        this.total.set(response.total);
        this.totalPaginas.set(response.total_paginas);
        this.loading.set(false);
      },
      error: (err) => {
        console.error('Error cargando ofertas:', err);
        this.loading.set(false);
      },
    });
  }

  aplicarFiltros(): void {
    this.pagina.set(1);
    this.cargarOfertas();
  }

  limpiarFiltros(): void {
    this.filtros = {};
    this.pagina.set(1);
    this.cargarOfertas();
  }

  cambiarPagina(nuevaPagina: number): void {
    this.pagina.set(nuevaPagina);
    this.cargarOfertas();
  }

  getPaginasVisibles(): number[] {
    const total = this.totalPaginas();
    const actual = this.pagina();
    const paginas: number[] = [];
    
    let inicio = Math.max(1, actual - 2);
    let fin = Math.min(total, actual + 2);
    
    if (fin - inicio < 4) {
      if (inicio === 1) fin = Math.min(total, 5);
      else inicio = Math.max(1, fin - 4);
    }
    
    for (let i = inicio; i <= fin; i++) {
      paginas.push(i);
    }
    
    return paginas;
  }

  ejecutarBusqueda(): void {
    this.buscando.set(true);
    this.mensajeBusqueda.set(null);
    
    this.ofertasService.ejecutarBusqueda(false).subscribe({
      next: (response) => {
        this.buscando.set(false);
        this.mensajeBusqueda.set(
          `Búsqueda completada: ${response.ofertas_encontradas} ofertas encontradas en ${(response.tiempo_ejecucion_ms / 1000).toFixed(1)}s`
        );
        this.cargarOfertas();
        
        // Limpiar mensaje después de 10 segundos
        setTimeout(() => this.mensajeBusqueda.set(null), 10000);
      },
      error: (err) => {
        this.buscando.set(false);
        console.error('Error en búsqueda:', err);
      },
    });
  }

  formatDate(dateStr: string): string {
    const date = new Date(dateStr);
    return date.toLocaleDateString('es-MX', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
    });
  }

  formatDateRelative(dateStr: string): string {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    
    if (diffDays === 0) return 'Hoy';
    if (diffDays === 1) return 'Ayer';
    if (diffDays < 7) return `Hace ${diffDays} días`;
    if (diffDays < 14) return 'Hace 1 semana';
    if (diffDays < 30) return `Hace ${Math.floor(diffDays / 7)} semanas`;
    
    return date.toLocaleDateString('es-MX', {
      day: '2-digit',
      month: 'short',
    });
  }
}
