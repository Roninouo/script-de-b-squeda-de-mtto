import { Component, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="login-container">
      <div class="login-card">
        <div class="login-header">
          <span class="material-icons logo">work</span>
          <h1>Buscador de Ofertas</h1>
          <p>Ingresa tu PIN para continuar</p>
        </div>
        
        <form (ngSubmit)="onSubmit()" class="login-form">
          <div class="form-group">
            <label for="pin">PIN de acceso</label>
            <input
              type="password"
              id="pin"
              [(ngModel)]="pin"
              name="pin"
              placeholder="Ingresa tu PIN"
              maxlength="10"
              [disabled]="loading()"
              autofocus
            />
          </div>
          
          <div class="error-message" *ngIf="error()">
            <span class="material-icons">error</span>
            {{ error() }}
          </div>
          
          <button type="submit" class="btn btn-primary btn-block" [disabled]="loading() || !pin">
            <span class="spinner" *ngIf="loading()"></span>
            <span *ngIf="!loading()">Ingresar</span>
          </button>
        </form>
        
        <div class="login-footer">
          <p>PIN por defecto: <code>1234</code></p>
          <p class="hint">Cambiar con variable de entorno APP_PIN</p>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .login-container {
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      background: linear-gradient(135deg, #1976d2 0%, #1565c0 100%);
      padding: 20px;
    }
    
    .login-card {
      background: white;
      border-radius: 12px;
      box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
      padding: 40px;
      width: 100%;
      max-width: 400px;
    }
    
    .login-header {
      text-align: center;
      margin-bottom: 32px;
    }
    
    .logo {
      font-size: 48px;
      color: var(--primary-color);
      margin-bottom: 16px;
    }
    
    .login-header h1 {
      font-size: 24px;
      font-weight: 500;
      margin-bottom: 8px;
      color: var(--text-primary);
    }
    
    .login-header p {
      color: var(--text-secondary);
      font-size: 14px;
    }
    
    .login-form {
      margin-bottom: 24px;
    }
    
    .form-group {
      margin-bottom: 20px;
    }
    
    .form-group label {
      display: block;
      margin-bottom: 8px;
      font-weight: 500;
      color: var(--text-primary);
    }
    
    .form-group input {
      font-size: 18px;
      text-align: center;
      letter-spacing: 4px;
    }
    
    .error-message {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 12px;
      background: #ffebee;
      border-radius: 4px;
      color: #c62828;
      margin-bottom: 16px;
      font-size: 14px;
    }
    
    .btn-block {
      width: 100%;
      padding: 14px;
      font-size: 16px;
    }
    
    .login-footer {
      text-align: center;
      color: var(--text-secondary);
      font-size: 13px;
    }
    
    .login-footer code {
      background: #f5f5f5;
      padding: 2px 6px;
      border-radius: 4px;
      font-family: monospace;
    }
    
    .login-footer .hint {
      font-size: 11px;
      margin-top: 4px;
      opacity: 0.7;
    }
  `],
})
export class LoginComponent {
  pin = '';
  loading = signal(false);
  error = signal<string | null>(null);

  constructor(
    private authService: AuthService,
    private router: Router
  ) {
    // Si ya está autenticado, redirigir
    if (this.authService.isAuthenticated()) {
      this.router.navigate(['/ofertas']);
    }
  }

  onSubmit(): void {
    if (!this.pin || this.loading()) return;

    this.loading.set(true);
    this.error.set(null);

    this.authService.login(this.pin).subscribe({
      next: () => {
        this.loading.set(false);
      },
      error: (err) => {
        this.loading.set(false);
        this.error.set(
          err.status === 401
            ? 'PIN incorrecto'
            : 'Error de conexión. Verifica que el servidor esté corriendo.'
        );
      },
    });
  }
}
