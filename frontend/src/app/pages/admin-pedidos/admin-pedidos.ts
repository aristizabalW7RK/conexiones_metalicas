import { Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DatePipe } from '@angular/common';
import { Pedido, PedidoService } from '../../services/pedidos';
import { SkeletonComponent } from '../../components/skeleton/skeleton';
import { ENTREGAS, ESTADOS_PEDIDO, estadoPedido } from '../../utils/estados-pedido';
import { enlaceWhatsapp } from '../../utils/estados-cotizacion';
import { formatearPesos, mensajeError } from '../../utils/formato';

@Component({
  selector: 'app-admin-pedidos',
  imports: [RouterLink, DatePipe, SkeletonComponent],
  templateUrl: './admin-pedidos.html',
  styleUrl: './admin-pedidos.css',
})
export class AdminPedidos {
  private pedidoService = inject(PedidoService);

  pedidos = signal<Pedido[]>([]);
  cargando = signal(true);
  error = signal('');
  filtro = signal<string>('');

  estados = ESTADOS_PEDIDO;
  etiqueta = (e: string) => estadoPedido(e).etiqueta;
  entregas = ENTREGAS;
  pesos = formatearPesos;
  subtotal = (precio: string, cantidad: number) => formatearPesos(Number(precio) * cantidad);

  filtrados = computed(() => {
    const f = this.filtro();
    return f ? this.pedidos().filter(p => p.estado === f) : this.pedidos();
  });
  cuenta = (estado: string) => this.pedidos().filter(p => p.estado === estado).length;

  constructor() {
    this.cargar();
  }

  cargar() {
    this.cargando.set(true);
    this.pedidoService.todos().subscribe({
      next: data => {
        this.pedidos.set(data);
        this.cargando.set(false);
      },
      error: err => {
        this.error.set(mensajeError(err, 'Error al cargar pedidos'));
        this.cargando.set(false);
      },
    });
  }

  cambiarEstado(p: Pedido, select: HTMLSelectElement) {
    const estado = select.value;
    if (estado === 'cancelado' && !confirm(`¿Cancelar el pedido #${p.id}? Las unidades vuelven al stock y no se puede reabrir.`)) {
      select.value = p.estado;
      return;
    }
    this.error.set('');
    this.pedidoService.cambiarEstado(p.id, estado).subscribe({
      next: actualizado => this.pedidos.update(l => l.map(x => (x.id === p.id ? actualizado : x))),
      error: err => {
        select.value = p.estado;
        this.error.set(mensajeError(err, 'Error al cambiar el estado'));
      },
    });
  }

  whatsapp(p: Pedido) {
    const nombre = p.nombre_cliente.trim().split(/\s+/)[0] ?? '';
    return enlaceWhatsapp(
      p.telefono,
      `Hola ${nombre}, te escribimos de Conexiones Metálicas por tu pedido #${p.id} de ${formatearPesos(p.total)}.`,
    );
  }
}
