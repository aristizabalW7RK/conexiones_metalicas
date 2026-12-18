import { Injectable, inject } from '@angular/core';
import { ApiService } from './api';

export interface PedidoItem {
  id: number;
  producto_id: number | null;
  nombre: string;
  referencia: string | null;
  imagen_url: string | null;
  precio_unitario: string;
  cantidad: number;
}

export interface Pedido {
  id: number;
  usuario_id: number | null;
  nombre_cliente: string;
  email: string;
  telefono: string;
  entrega: 'domicilio' | 'recoger';
  direccion: string | null;
  notas: string | null;
  total: string;
  estado: string;
  created_at: string;
  items: PedidoItem[];
}

export interface NuevoPedido {
  items: { producto_id: number; cantidad: number }[];
  telefono: string;
  entrega: 'domicilio' | 'recoger';
  direccion?: string;
  notas?: string;
}

@Injectable({ providedIn: 'root' })
export class PedidoService {
  private api = inject(ApiService);

  crear(datos: NuevoPedido) {
    return this.api.post<Pedido>('/api/pedidos', datos);
  }

  mios() {
    return this.api.get<Pedido[]>('/api/pedidos/mios');
  }

  cancelar(id: number) {
    return this.api.post<Pedido>(`/api/pedidos/${id}/cancelar`, {});
  }

  todos(estado?: string) {
    return this.api.get<Pedido[]>('/api/pedidos', estado ? { estado } : undefined);
  }

  cambiarEstado(id: number, estado: string) {
    return this.api.patch<Pedido>(`/api/pedidos/${id}/estado`, { estado });
  }
}
