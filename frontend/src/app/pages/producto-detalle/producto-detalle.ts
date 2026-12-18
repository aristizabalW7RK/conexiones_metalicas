import { Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Title } from '@angular/platform-browser';
import { Producto, ProductoService, imagenesOrdenadas } from '../../services/productos';
import { CarritoService } from '../../services/carrito';
import { GuardadosService } from '../../services/guardados';
import { VisorImagenes } from '../../components/visor-imagenes/visor-imagenes';
import { formatearPesos } from '../../utils/formato';

@Component({
  selector: 'app-producto-detalle',
  imports: [RouterLink, VisorImagenes],
  templateUrl: './producto-detalle.html',
  styleUrl: './producto-detalle.css',
})
export class ProductoDetalle {
  private productoService = inject(ProductoService);
  private titulo = inject(Title);
  carrito = inject(CarritoService);
  guardados = inject(GuardadosService);

  producto = signal<Producto | null>(null);
  cargando = signal(true);
  error = signal('');
  indice = signal(0);
  visorAbierto = signal(false);
  cantidad = signal(1);
  aviso = signal('');

  imagenes = computed(() => {
    const p = this.producto();
    return p ? imagenesOrdenadas(p).map(i => i.url) : [];
  });
  enCarrito = computed(() => {
    const p = this.producto();
    return p ? this.carrito.cantidadDe(p.id) : 0;
  });
  /** Cuántas unidades más se pueden agregar sin pasar del stock. */
  maximo = computed(() => Math.max(0, (this.producto()?.stock ?? 0) - this.enCarrito()));

  pesos = formatearPesos;

  constructor() {
    inject(ActivatedRoute).paramMap.pipe(takeUntilDestroyed()).subscribe(params => {
      this.cargar(Number(params.get('id')));
    });
  }

  cargar(id: number) {
    this.cargando.set(true);
    this.error.set('');
    this.indice.set(0);
    this.cantidad.set(1);
    this.aviso.set('');
    this.productoService.obtenerProducto(id).subscribe({
      next: p => {
        this.producto.set(p);
        this.cargando.set(false);
        this.titulo.setTitle(`${p.nombre} | Conexiones Metálicas`);
      },
      error: err => {
        this.producto.set(null);
        this.error.set(err.status === 404 ? 'Este producto no existe o fue retirado.' : 'No pudimos cargar el producto. Intenta de nuevo.');
        this.cargando.set(false);
      },
    });
  }

  cambiarCantidad(paso: number) {
    this.cantidad.update(c => Math.max(1, Math.min(c + paso, this.maximo() || 1)));
  }

  agregar() {
    const p = this.producto();
    if (!p) return;
    const agregadas = this.carrito.agregar(p, this.cantidad());
    this.aviso.set(
      agregadas === 0
        ? 'Ya tienes en el carrito todas las unidades disponibles.'
        : `Agregaste ${agregadas} ${agregadas === 1 ? 'unidad' : 'unidades'} al carrito.`,
    );
    this.cantidad.set(1);
  }
}
