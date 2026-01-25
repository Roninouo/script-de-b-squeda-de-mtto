import { Routes } from '@angular/router';
import { authGuard } from './guards/auth.guard';

export const routes: Routes = [
  {
    path: '',
    redirectTo: 'ofertas',
    pathMatch: 'full',
  },
  {
    path: 'login',
    loadComponent: () =>
      import('./pages/login/login.component').then((m) => m.LoginComponent),
  },
  {
    path: 'ofertas',
    loadComponent: () =>
      import('./pages/ofertas/ofertas.component').then((m) => m.OfertasComponent),
    canActivate: [authGuard],
  },
  {
    path: 'config',
    loadComponent: () =>
      import('./pages/config/config.component').then((m) => m.ConfigComponent),
    canActivate: [authGuard],
  },
  {
    path: 'health',
    loadComponent: () =>
      import('./pages/health/health.component').then((m) => m.HealthComponent),
    canActivate: [authGuard],
  },
  {
    path: '**',
    redirectTo: 'ofertas',
  },
];
