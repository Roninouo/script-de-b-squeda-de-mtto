import { Component } from '@angular/core';
import { RouterOutlet, RouterLink, RouterLinkActive } from '@angular/router';
import { CommonModule } from '@angular/common';
import { AuthService } from './services/auth.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <div class="app-container">
      <!-- Navbar -->
      <nav class="navbar" *ngIf="authService.isAuthenticated()">
        <div class="nav-brand">
          <span class="material-icons">work</span>
          <span class="brand-text">Buscador de Ofertas</span>
        </div>
        
        <div class="nav-links">
          <a routerLink="/ofertas" routerLinkActive="active">
            <span class="material-icons">list</span>
            Ofertas
          </a>
          <a routerLink="/health" routerLinkActive="active">
            <span class="material-icons">health_and_safety</span>
            Estado
          </a>
          <a routerLink="/config" routerLinkActive="active">
            <span class="material-icons">settings</span>
            Config
          </a>
        </div>
        
        <div class="nav-actions">
          <button class="btn btn-secondary" (click)="logout()">
            <span class="material-icons">logout</span>
            Salir
          </button>
        </div>
      </nav>
      
      <!-- Main content -->
      <main class="main-content">
        <router-outlet></router-outlet>
      </main>
    </div>
  `,
  styles: [`
    .app-container {
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }
    
    .navbar {
      background: white;
      box-shadow: 0 2px 4px rgba(0,0,0,0.1);
      padding: 0 24px;
      height: 64px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      position: sticky;
      top: 0;
      z-index: 100;
    }
    
    .nav-brand {
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--primary-color);
      font-size: 20px;
      font-weight: 500;
    }
    
    .nav-links {
      display: flex;
      gap: 8px;
    }
    
    .nav-links a {
      display: flex;
      align-items: center;
      gap: 4px;
      padding: 8px 16px;
      text-decoration: none;
      color: var(--text-secondary);
      border-radius: 4px;
      transition: all 0.2s;
    }
    
    .nav-links a:hover {
      background: #f5f5f5;
      color: var(--primary-color);
    }
    
    .nav-links a.active {
      background: rgba(25, 118, 210, 0.1);
      color: var(--primary-color);
    }
    
    .nav-actions button {
      display: flex;
      align-items: center;
      gap: 4px;
    }
    
    .main-content {
      flex: 1;
      padding: 24px;
      background: var(--background);
    }
    
    .material-icons {
      font-size: 20px;
    }
    
    @media (max-width: 768px) {
      .navbar {
        padding: 0 16px;
      }
      
      .brand-text {
        display: none;
      }
      
      .nav-links a span:last-child {
        display: none;
      }
    }
  `],
})
export class AppComponent {
  constructor(public authService: AuthService) {}
  
  logout(): void {
    this.authService.logout();
  }
}
