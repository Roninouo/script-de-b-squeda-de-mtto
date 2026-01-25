import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface ConectorHealth {
  nombre: string;
  funcionando: boolean;
  ofertas_encontradas: number;
  tiempo_respuesta_ms: number;
  error: string | null;
}

export interface HealthResponse {
  conectores: ConectorHealth[];
  conectores_activos: number;
  total_conectores: number;
  total_ofertas: number;
  timestamp: string;
}

export interface Estadisticas {
  total_ofertas: number;
  ofertas_ultima_semana: number;
  ofertas_por_fuente: Record<string, number>;
  ofertas_por_dia: Array<{ fecha: string; cantidad: number }>;
  promedio_salario_min: number | null;
  promedio_salario_max: number | null;
  conectores_activos: number;
  ultima_busqueda: string | null;
  metricas_recientes: any[];
}

export interface ConfigResponse {
  palabras_clave_incluir: string[];
  palabras_clave_excluir: string[];
  ubicaciones: string[];
  salario_minimo: number;
  moneda: string;
  plataformas_activas: string[];
  limite_por_fuente: number;
  hora_programada: string;
}

@Injectable({
  providedIn: 'root',
})
export class HealthService {
  private readonly API_URL = '/api';

  constructor(private http: HttpClient) {}

  getHealth(): Observable<HealthResponse> {
    return this.http.get<HealthResponse>(`${this.API_URL}/health`);
  }

  getHealthRapido(): Observable<{ status: string; timestamp: string }> {
    return this.http.get<{ status: string; timestamp: string }>(`${this.API_URL}/health/rapido`);
  }

  getEstadisticas(): Observable<Estadisticas> {
    return this.http.get<Estadisticas>(`${this.API_URL}/stats`);
  }

  getConfig(): Observable<ConfigResponse> {
    return this.http.get<ConfigResponse>(`${this.API_URL}/stats/config`);
  }
}
