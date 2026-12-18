import { Injectable, computed, effect, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { ApiService } from './api';
import { AuthService } from './auth';
import { Producto } from './productos';

export interface Guardado {
  id: number;
  producto: Producto;
  created_at: string;
}

/** "Guardar para después": se guarda en la cuenta, así se ve desde cualquier dispositivo. */
@Injectable({ providedIn: 'root' })
export class GuardadosService {
  private api = inject(ApiService);
  private auth = inject(AuthService);
  private router = inject(Router);

  readonly lista = signal<Guardado[]>([]);
  readonly ids = computed(() => new Set(this.lista().map(g => g.producto.id)));

  constructor() {
    effect(() => {
      if (this.auth.usuario()) this.cargar();
      else this.lista.set([]);
    });
  }

  cargar() {
    this.api.get<Guardado[]>('/api/favoritos').subscribe({
      next: lista => this.lista.set(lista),
      error: () => this.lista.set([]),
    });
  }

  estaGuardado(productoId: number): boolean {
    return this.ids().has(productoId);
  }

  /** Sin sesión lleva a ingresar y vuelve a la página actual. Devuelve false en ese caso. */
  requiereSesion(): boolean {
    if (this.auth.usuario()) return true;
    this.router.navigate(['/login'], { queryParams: { volver: this.router.url } });
    return false;
  }

  guardar(producto: Producto) {
    if (!this.requiereSesion() || this.estaGuardado(producto.id)) return;
    // Se muestra guardado de inmediato; si falla, se revierte
    const temporal: Guardado = { id: -producto.id, producto, created_at: new Date().toISOString() };
    this.lista.update(l => [temporal, ...l]);
    this.api.put<Guardado>(`/api/favoritos/${producto.id}`, {}).subscribe({
      next: g => this.lista.update(l => l.map(x => (x.id === temporal.id ? g : x))),
      error: () => this.lista.update(l => l.filter(x => x.id !== temporal.id)),
    });
  }

  quitar(productoId: number) {
    const antes = this.lista();
    this.lista.update(l => l.filter(g => g.producto.id !== productoId));
    this.api.delete(`/api/favoritos/${productoId}`).subscribe({ error: () => this.lista.set(antes) });
  }

  alternar(producto: Producto) {
    if (this.estaGuardado(producto.id)) this.quitar(producto.id);
    else this.guardar(producto);
  }
}
