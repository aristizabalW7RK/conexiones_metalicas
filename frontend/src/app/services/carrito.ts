import { Injectable, computed, effect, signal } from '@angular/core';
import { Producto } from './productos';

export interface ItemCarrito {
  producto_id: number;
  nombre: string;
  referencia: string | null;
  precio: number;
  imagen_url: string | null;
  stock: number;
  cantidad: number;
  /** false si el producto se borró o dejó de estar disponible */
  disponible: boolean;
}

const CLAVE = 'carrito';

function leer(): ItemCarrito[] {
  try {
    const datos = JSON.parse(localStorage.getItem(CLAVE) ?? '[]');
    return Array.isArray(datos) ? datos.filter(i => i && typeof i.producto_id === 'number' && i.cantidad > 0) : [];
  } catch {
    return [];
  }
}

/**
 * Carrito guardado en el navegador: funciona sin cuenta.
 * Los precios que muestra son orientativos; el servidor recalcula todo al hacer el pedido.
 */
@Injectable({ providedIn: 'root' })
export class CarritoService {
  readonly items = signal<ItemCarrito[]>(leer());
  readonly cantidadTotal = computed(() => this.items().reduce((n, i) => n + i.cantidad, 0));
  readonly total = computed(() =>
    this.items().filter(i => i.disponible).reduce((t, i) => t + i.precio * i.cantidad, 0),
  );

  constructor() {
    effect(() => localStorage.setItem(CLAVE, JSON.stringify(this.items())));
    // Si el carrito cambia en otra pestaña, esta se actualiza
    window.addEventListener('storage', e => {
      if (e.key === CLAVE) this.items.set(leer());
    });
  }

  cantidadDe(productoId: number): number {
    return this.items().find(i => i.producto_id === productoId)?.cantidad ?? 0;
  }

  /** Agrega unidades sin pasar del stock. Devuelve cuántas se agregaron de verdad. */
  agregar(p: Producto, cantidad = 1): number {
    const actual = this.cantidadDe(p.id);
    const nueva = Math.min(actual + cantidad, p.stock);
    if (nueva <= actual) return 0;
    const item = this.desdeProducto(p, nueva);
    this.items.update(items =>
      actual ? items.map(i => (i.producto_id === p.id ? item : i)) : [...items, item],
    );
    return nueva - actual;
  }

  cambiarCantidad(productoId: number, cantidad: number) {
    this.items.update(items =>
      items.map(i =>
        i.producto_id === productoId ? { ...i, cantidad: Math.max(1, Math.min(cantidad, i.stock || 1)) } : i,
      ),
    );
  }

  quitar(productoId: number) {
    this.items.update(items => items.filter(i => i.producto_id !== productoId));
  }

  vaciar() {
    this.items.set([]);
  }

  /** Actualiza nombre, precio y stock con los datos actuales del catálogo. */
  sincronizar(productos: Producto[]) {
    const porId = new Map(productos.map(p => [p.id, p]));
    this.items.update(items =>
      items.map(i => {
        const p = porId.get(i.producto_id);
        if (!p || !p.disponible) return { ...i, disponible: false };
        return this.desdeProducto(p, Math.min(i.cantidad, Math.max(p.stock, 1)));
      }),
    );
  }

  private desdeProducto(p: Producto, cantidad: number): ItemCarrito {
    return {
      producto_id: p.id,
      nombre: p.nombre,
      referencia: p.referencia,
      precio: Number(p.precio),
      imagen_url: p.imagen_url,
      stock: p.stock,
      cantidad,
      disponible: p.disponible && p.stock > 0,
    };
  }
}
