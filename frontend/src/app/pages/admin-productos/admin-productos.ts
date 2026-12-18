import { Component, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api';
import { ProductoService, Producto, imagenesOrdenadas } from '../../services/productos';
import { formatearPesos, mensajeError } from '../../utils/formato';
import { SkeletonComponent } from '../../components/skeleton/skeleton';

@Component({
  selector: 'app-admin-productos',
  imports: [FormsModule, RouterLink, SkeletonComponent],
  templateUrl: './admin-productos.html',
  styleUrl: './admin-productos.css',
})
export class AdminProductos {
  private api = inject(ApiService);
  private productoService = inject(ProductoService);

  productos = signal<Producto[]>([]);
  cargando = signal(false);
  cargandoLista = signal(true);

  nombre = signal('');
  descripcion = signal('');
  referencia = signal('');
  precio = signal<number | null>(null);
  stock = signal<number>(0);
  disponible = signal(true);
  error = signal('');
  exitoso = signal('');
  productoEditando = signal<Producto | null>(null);

  productoIdImagen = signal<number | null>(null);
  imagenError = signal('');
  /** Texto de progreso, p. ej. "2 de 5"; vacío si no se está subiendo nada */
  subiendo = signal('');
  pesos = formatearPesos;
  ordenadas = imagenesOrdenadas;

  constructor() {
    this.cargarProductos();
  }

  cargarProductos() {
    this.cargandoLista.set(true);
    this.productoService.obtenerProductos(false).subscribe({
      next: prods => {
        this.productos.set(prods);
        this.cargandoLista.set(false);
      },
      error: err => {
        this.error.set(err.error?.detail || 'Error al cargar productos');
        this.cargandoLista.set(false);
      },
    });
  }

  crearProducto() {
    if (!this.nombre().trim() || this.precio() === null) {
      this.error.set('Nombre y precio son obligatorios');
      return;
    }
    if (Number(this.precio()) <= 0) {
      this.error.set('El precio debe ser mayor que 0');
      return;
    }
    if ((this.stock() || 0) < 0) {
      this.error.set('El stock no puede ser negativo');
      return;
    }
    this.cargando.set(true);
    this.error.set('');
    this.exitoso.set('');

    if (this.productoEditando()) {
      const id = this.productoEditando()!.id;
      this.api.put<Producto>(`/api/productos/${id}`, {
        nombre: this.nombre(),
        descripcion: this.descripcion() || null,
        referencia: this.referencia() || null,
        precio: this.precio(),
        stock: this.stock() || 0,
        disponible: this.disponible(),
      }).subscribe({
        next: () => {
          this.exitoso.set('Producto actualizado');
          this.cancelarEdicionProducto();
          this.cargando.set(false);
          this.cargarProductos();
        },
        error: err => {
          this.error.set(mensajeError(err, 'Error al actualizar producto'));
          this.cargando.set(false);
        },
      });
    } else {
      this.api.post<Producto>('/api/productos', {
        nombre: this.nombre(),
        descripcion: this.descripcion() || null,
        referencia: this.referencia() || null,
        precio: this.precio(),
        stock: this.stock() || 0,
        disponible: this.disponible(),
      }).subscribe({
        next: prod => {
          this.exitoso.set('Producto creado correctamente');
          this.cargando.set(false);
          this.nombre.set('');
          this.descripcion.set('');
          this.referencia.set('');
          this.precio.set(null);
          this.stock.set(0);
          this.disponible.set(true);
          this.productoIdImagen.set(prod.id);
          this.cargarProductos();
        },
        error: err => {
          this.error.set(mensajeError(err, 'Error al crear producto'));
          this.cargando.set(false);
        },
      });
    }
  }

  editarProducto(producto: Producto) {
    this.productoEditando.set(producto);
    this.nombre.set(producto.nombre);
    this.descripcion.set(producto.descripcion || '');
    this.referencia.set(producto.referencia || '');
    this.precio.set(Number(producto.precio));
    this.stock.set(producto.stock);
    this.disponible.set(producto.disponible);
    this.error.set('');
    this.exitoso.set('');
    this.productoIdImagen.set(producto.id);
  }

  cancelarEdicionProducto() {
    this.productoEditando.set(null);
    this.nombre.set('');
    this.descripcion.set('');
    this.referencia.set('');
    this.precio.set(null);
    this.stock.set(0);
    this.disponible.set(true);
    this.productoIdImagen.set(null);
  }

  /** Sube los archivos elegidos uno por uno (cada petición debe pesar poco para Vercel). */
  async subirImagenes(productoId: number, input: HTMLInputElement) {
    const archivos = Array.from(input.files ?? []);
    input.value = ''; // permite volver a elegir los mismos archivos
    if (!archivos.length) return;
    this.imagenError.set('');
    const fallidas: string[] = [];
    for (const [i, archivo] of archivos.entries()) {
      this.subiendo.set(`${i + 1} de ${archivos.length}`);
      try {
        await firstValueFrom(this.productoService.subirImagen(productoId, archivo));
      } catch (err) {
        fallidas.push(`${archivo.name}: ${mensajeError(err, 'no se pudo subir')}`);
      }
    }
    this.subiendo.set('');
    if (fallidas.length) this.imagenError.set(fallidas.join(' · '));
    this.cargarProductos();
  }

  marcarPortada(productoId: number, imagenId: number) {
    this.productoService.marcarPortada(productoId, imagenId).subscribe({
      next: () => this.cargarProductos(),
      error: err => this.error.set(mensajeError(err, 'No se pudo cambiar la portada')),
    });
  }

  eliminarImagen(productoId: number, imagenId: number) {
    if (!confirm('¿Eliminar esta imagen?')) return;
    this.api.delete(`/api/productos/${productoId}/imagenes/${imagenId}`).subscribe({
      next: () => this.cargarProductos(),
      error: err => this.error.set(err.error?.detail || 'Error al eliminar imagen'),
    });
  }

  eliminarProducto(id: number) {
    if (!confirm('¿Eliminar este producto?')) return;
    this.productoService.eliminarProducto(id).subscribe({
      next: () => this.cargarProductos(),
      error: err => this.error.set(err.error?.detail || 'Error al eliminar producto'),
    });
  }
}
