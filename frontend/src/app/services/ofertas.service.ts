import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface Oferta {
  id: string;
  titulo: string;
  empresa: string | null;
  url: string;
  fuente: string;
  ubicacion: string | null;
  modalidad: string | null;
  tipo_contrato: string | null;
  seniority: string | null;
  salario_min: number | null;
  salario_max: number | null;
  moneda: string | null;
  fecha_publicacion: string | null;
  descripcion_resumen: string | null;
  scraped_at: string;
}

export interface OfertasResponse {
  ofertas: Oferta[];
  total: number;
  pagina: number;
  por_pagina: number;
  total_paginas: number;
}

export interface FiltrosOfertas {
  fuente?: string;
  ubicacion?: string;
  salario_min?: number;
  fecha_desde?: string;
  busqueda?: string;
}

export interface BusquedaResponse {
  ofertas_encontradas: number;
  ofertas_nuevas: number;
  tiempo_ejecucion_ms: number;
  mensaje: string;
}

@Injectable({
  providedIn: 'root',
})
export class OfertasService {
  private readonly API_URL = '/api';

  constructor(private http: HttpClient) {}

  getOfertas(
    pagina: number = 1,
    porPagina: number = 20,
    filtros?: FiltrosOfertas
  ): Observable<OfertasResponse> {
    let params = new HttpParams()
      .set('pagina', pagina.toString())
      .set('por_pagina', porPagina.toString());

    if (filtros) {
      if (filtros.fuente) params = params.set('fuente', filtros.fuente);
      if (filtros.ubicacion) params = params.set('ubicacion', filtros.ubicacion);
      if (filtros.salario_min) params = params.set('salario_min', filtros.salario_min.toString());
      if (filtros.fecha_desde) params = params.set('fecha_desde', filtros.fecha_desde);
      if (filtros.busqueda) params = params.set('busqueda', filtros.busqueda);
    }

    return this.http.get<OfertasResponse>(`${this.API_URL}/ofertas`, { params });
  }

  getOferta(id: string): Observable<Oferta> {
    return this.http.get<Oferta>(`${this.API_URL}/ofertas/${id}`);
  }

  getFuentes(): Observable<string[]> {
    return this.http.get<string[]>(`${this.API_URL}/ofertas/fuentes/lista`);
  }

  ejecutarBusqueda(enviarCorreo: boolean = false): Observable<BusquedaResponse> {
    return this.http.post<BusquedaResponse>(`${this.API_URL}/busqueda/ejecutar-sincrono`, {
      enviar_correo: enviarCorreo,
    });
  }

  getEstadoBusqueda(): Observable<{ en_progreso: boolean; ultimo_resultado: any }> {
    return this.http.get<{ en_progreso: boolean; ultimo_resultado: any }>(
      `${this.API_URL}/busqueda/estado`
    );
  }
}
