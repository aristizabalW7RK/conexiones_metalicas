import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ProductoService, Producto } from '../../services/productos';
import { CarritoService } from '../../services/carrito';
import { GuardadosService } from '../../services/guardados';
import { SkeletonComponent } from '../../components/skeleton/skeleton';
import { formatearPesos } from '../../utils/formato';

@Component({
  selector: 'app-productos',
  imports: [SkeletonComponent, RouterLink],
  templateUrl: './productos.html',
  styleUrl: './productos.css',
})
export class Productos {
  private productoService = inject(ProductoService);
  carrito = inject(CarritoService);
  guardados = inject(GuardadosService);
  /** Id del producto recién agregado, para mostrar "✓ Agregado" un momento */
  agregado = signal<number | null>(null);
  private temporizador?: ReturnType<typeof setTimeout>;
  pesos = formatearPesos;

  productos = signal<Producto[]>([]);
  cargando = signal(true);
  error = signal('');
  soloDisponibles = signal(true);

  constructor() {
    this.cargarProductos();
  }

  cargarProductos() {
    this.cargando.set(true);
    this.error.set('');
    this.productoService.obtenerProductos(this.soloDisponibles()).subscribe({
      next: prods => {
        this.productos.set(prods);
        this.cargando.set(false);
      },
      error: () => {
        this.error.set('Error al cargar productos. Intenta de nuevo más tarde.');
        this.cargando.set(false);
      },
    });
  }

  toggleDisponibles() {
    this.soloDisponibles.update(v => !v);
    this.cargarProductos();
  }

  agregar(p: Producto) {
    if (this.carrito.agregar(p, 1) > 0) {
      this.agregado.set(p.id);
      clearTimeout(this.temporizador);
      this.temporizador = setTimeout(() => this.agregado.set(null), 1500);
    }
  }
}
