import { Component, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { DatePipe } from '@angular/common';
import { Pedido, PedidoService } from '../../services/pedidos';
import { SkeletonComponent } from '../../components/skeleton/skeleton';
import { ENTREGAS, estadoPedido } from '../../utils/estados-pedido';
import { formatearPesos, mensajeError } from '../../utils/formato';

@Component({
  selector: 'app-mis-pedidos',
  imports: [RouterLink, DatePipe, SkeletonComponent],
  templateUrl: './mis-pedidos.html',
  styleUrl: './mis-pedidos.css',
})
export class MisPedidos {
  private pedidoService = inject(PedidoService);

  pedidos = signal<Pedido[]>([]);
  cargando = signal(true);
  error = signal('');
  /** Id del pedido recién hecho (viene del carrito) */
  nuevo = Number(inject(ActivatedRoute).snapshot.queryParamMap.get('nuevo')) || null;

  estado = estadoPedido;
  entregas = ENTREGAS;
  pesos = formatearPesos;
  subtotal = (precio: string, cantidad: number) => formatearPesos(Number(precio) * cantidad);

  constructor() {
    this.pedidoService.mios().subscribe({
      next: data => {
        this.pedidos.set(data);
        this.cargando.set(false);
      },
      error: err => {
        this.error.set(mensajeError(err, 'No pudimos cargar tus pedidos. Intenta de nuevo.'));
        this.cargando.set(false);
      },
    });
  }

  cancelar(p: Pedido) {
    if (!confirm(`¿Cancelar el pedido #${p.id}?`)) return;
    this.error.set('');
    this.pedidoService.cancelar(p.id).subscribe({
      next: actualizado => this.pedidos.update(l => l.map(x => (x.id === p.id ? actualizado : x))),
      error: err => this.error.set(mensajeError(err, 'No se pudo cancelar el pedido.')),
    });
  }
}
