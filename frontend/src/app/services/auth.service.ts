import { Injectable, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { tap, catchError } from 'rxjs/operators';
import { of } from 'rxjs';

interface LoginResponse {
  token: string;
  expires_at: string;
  message: string;
}

@Injectable({
  providedIn: 'root',
})
export class AuthService {
  private readonly TOKEN_KEY = 'auth_token';
  private readonly EXPIRES_KEY = 'token_expires';
  
  private authenticated = signal(this.checkStoredToken());

  constructor(
    private http: HttpClient,
    private router: Router
  ) {}

  isAuthenticated(): boolean {
    return this.authenticated();
  }

  getToken(): string | null {
    return localStorage.getItem(this.TOKEN_KEY);
  }

  login(pin: string) {
    return this.http.post<LoginResponse>('/api/auth/login', { pin }).pipe(
      tap((response) => {
        localStorage.setItem(this.TOKEN_KEY, response.token);
        localStorage.setItem(this.EXPIRES_KEY, response.expires_at);
        this.authenticated.set(true);
        this.router.navigate(['/ofertas']);
      }),
      catchError((error) => {
        console.error('Login failed:', error);
        throw error;
      })
    );
  }

  logout(): void {
    localStorage.removeItem(this.TOKEN_KEY);
    localStorage.removeItem(this.EXPIRES_KEY);
    this.authenticated.set(false);
    this.router.navigate(['/login']);
  }

  private checkStoredToken(): boolean {
    const token = localStorage.getItem(this.TOKEN_KEY);
    const expires = localStorage.getItem(this.EXPIRES_KEY);
    
    if (!token || !expires) {
      return false;
    }
    
    const expiresDate = new Date(expires);
    if (expiresDate <= new Date()) {
      this.logout();
      return false;
    }
    
    return true;
  }
}
