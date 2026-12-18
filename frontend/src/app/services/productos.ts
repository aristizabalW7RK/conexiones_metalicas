import { Injectable, inject } from '@angular/core';
import { ApiService } from './api';

export interface ImagenProducto {
  id: number;
  url: string;
  es_portada: boolean;
  orden: number;
}

export interface Producto {
  id: number;
  nombre: string;
  descripcion: string | null;
  referencia: string | null;
  precio: string;
  stock: number;
  disponible: boolean;
  imagen_url: string | null;
  imagenes: ImagenProducto[];
  created_at: string;
}

@Injectable({ providedIn: 'root' })
export class ProductoService {
  private api = inject(ApiService);

  obtenerProductos(soloDisponibles = true) {
    const params = { solo_disponibles: String(soloDisponibles) };
    return this.api.get<Producto[]>('/api/productos', params);
  }

  obtenerProducto(id: number) {
    return this.api.get<Producto>(`/api/productos/${id}`);
  }

  subirImagen(productoId: number, archivo: File) {
    const datos = new FormData();
    datos.append('file', archivo);
    return this.api.post<ImagenProducto>(`/api/productos/${productoId}/imagenes`, datos);
  }

  marcarPortada(productoId: number, imagenId: number) {
    return this.api.put<ImagenProducto>(`/api/productos/${productoId}/imagenes/${imagenId}/portada`, {});
  }

  eliminarProducto(id: number) {
    return this.api.delete(`/api/productos/${id}`);
  }
}

/** Imágenes del producto con la portada primero. */
export function imagenesOrdenadas(p: Producto): ImagenProducto[] {
  const imgs = [...(p.imagenes ?? [])].sort((a, b) => a.orden - b.orden || a.id - b.id);
  const i = imgs.findIndex(img => img.es_portada || img.url === p.imagen_url);
  if (i > 0) imgs.unshift(...imgs.splice(i, 1));
  return imgs;
}
