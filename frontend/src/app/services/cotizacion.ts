import { Injectable, inject } from '@angular/core';
import { ApiService } from './api';

/** Nombre, email y usuario los toma el servidor de la cuenta con sesión iniciada. */
export interface CotizacionData {
  telefono: string;
  tipo_trabajo: string;
  descripcion: string;
  direccion?: string;
}

export interface CotizacionResponse {
  id: number;
  nombre_cliente: string;
  telefono: string;
  email: string;
  tipo_trabajo: string;
  descripcion: string;
  direccion: string | null;
  usuario_id: number | null;
  estado: string;
  created_at: string;
}

@Injectable({ providedIn: 'root' })
export class CotizacionService {
  private api = inject(ApiService);

  crear(datos: CotizacionData) {
    return this.api.post<CotizacionResponse>('/api/cotizaciones', datos);
  }

  /** Las cotizaciones de la cuenta con sesión iniciada. */
  mias() {
    return this.api.get<CotizacionResponse[]>('/api/cotizaciones/mias');
  }
}
