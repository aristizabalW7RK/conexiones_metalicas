import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth';
import { CarritoService, ItemCarrito } from '../../services/carrito';
import { GuardadosService } from '../../services/guardados';
import { PedidoService } from '../../services/pedidos';
import { Producto, ProductoService } from '../../services/productos';
import { formatearPesos, formatearTelefono, mensajeError } from '../../utils/formato';

@Component({
  selector: 'app-carrito',
  imports: [FormsModule, RouterLink],
  templateUrl: './carrito.html',
  styleUrl: './carrito.css',
})
export class Carrito {
  private productoService = inject(ProductoService);
  private pedidoService = inject(PedidoService);
  private router = inject(Router);
  auth = inject(AuthService);
  carrito = inject(CarritoService);
  guardados = inject(GuardadosService);

  pesos = formatearPesos;

  /** Productos del catálogo por id: para mover guardados al carrito con datos actuales */
  catalogo = signal<Map<number, Producto>>(new Map());
  disponibles = computed(() => this.carrito.items().filter(i => i.disponible));
  noDisponibles = computed(() => this.carrito.items().filter(i => !i.disponible));

  entrega = signal<'recoger' | 'domicilio'>('recoger');
  direccion = signal('');
  notas = signal('');
  telefonoDigitos = signal('');
  telefonoFormateado = computed(() => formatearTelefono(this.telefonoDigitos()));
  telefonoCompleto = computed(() => /^3\d{9}$/.test(this.telefonoDigitos()));

  enviando = signal(false);
  error = signal('');

  constructor() {
    // Refresca precios y stock del carrito con el catálogo actual
    this.productoService.obtenerProductos(false).subscribe({
      next: productos => {
        this.catalogo.set(new Map(productos.map(p => [p.id, p])));
        this.carrito.sincronizar(productos);
      },
    });
    effect(() => {
      const tel = this.auth.usuario()?.telefono;
      if (tel && !this.telefonoDigitos()) this.telefonoDigitos.set(tel.replace(/\D/g, '').slice(-10));
    });
  }

  onTelefono(event: Event) {
    const input = event.target as HTMLInputElement;
    const digitos = input.value.replace(/\D/g, '').slice(0, 10);
    this.telefonoDigitos.set(digitos);
    input.value = formatearTelefono(digitos);
  }

  cambiar(item: ItemCarrito, paso: number) {
    this.carrito.cambiarCantidad(item.producto_id, item.cantidad + paso);
  }

  guardarParaDespues(item: ItemCarrito) {
    const producto = this.catalogo().get(item.producto_id);
    if (!producto || !this.guardados.requiereSesion()) return;
    this.guardados.guardar(producto);
    this.carrito.quitar(item.producto_id);
  }

  moverAlCarrito(producto: Producto) {
    const actual = this.catalogo().get(producto.id) ?? producto;
    if (this.carrito.agregar(actual, 1) > 0) this.guardados.quitar(producto.id);
  }

  hacerPedido() {
    this.error.set('');
    if (!this.disponibles().length) return;
    if (!this.telefonoCompleto()) {
      this.error.set('Escribe un celular colombiano de 10 dígitos (ej: 300 111 1111).');
      return;
    }
    if (this.entrega() === 'domicilio' && !this.direccion().trim()) {
      this.error.set('Escribe la dirección de entrega.');
      return;
    }
    this.enviando.set(true);
    this.pedidoService.crear({
      items: this.disponibles().map(i => ({ producto_id: i.producto_id, cantidad: i.cantidad })),
      telefono: this.telefonoDigitos(),
      entrega: this.entrega(),
      direccion: this.entrega() === 'domicilio' ? this.direccion().trim() : undefined,
      notas: this.notas().trim() || undefined,
    }).subscribe({
      next: pedido => {
        this.carrito.vaciar();
        this.router.navigate(['/mis-pedidos'], { queryParams: { nuevo: pedido.id } });
      },
      error: err => {
        this.enviando.set(false);
        this.error.set(mensajeError(err, 'No pudimos crear el pedido. Intenta de nuevo.'));
        // Si el problema fue de stock, se actualizan las cantidades disponibles
        if (err.status === 400) {
          this.productoService.obtenerProductos(false).subscribe(p => this.carrito.sincronizar(p));
        }
      },
    });
  }
}
