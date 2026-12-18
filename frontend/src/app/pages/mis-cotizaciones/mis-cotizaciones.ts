import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { DatePipe } from '@angular/common';
import { CotizacionResponse, CotizacionService } from '../../services/cotizacion';
import { SkeletonComponent } from '../../components/skeleton/skeleton';
import { estadoParaCliente } from '../../utils/estados-cotizacion';

@Component({
  selector: 'app-mis-cotizaciones',
  imports: [RouterLink, DatePipe, SkeletonComponent],
  templateUrl: './mis-cotizaciones.html',
  styleUrl: './mis-cotizaciones.css',
})
export class MisCotizaciones {
  private cotizacionService = inject(CotizacionService);

  cotizaciones = signal<CotizacionResponse[]>([]);
  cargando = signal(true);
  error = signal('');
  estado = estadoParaCliente;

  constructor() {
    this.cotizacionService.mias().subscribe({
      next: data => {
        this.cotizaciones.set(data);
        this.cargando.set(false);
      },
      error: err => {
        this.error.set(err.error?.detail || 'No pudimos cargar tus cotizaciones. Intenta de nuevo.');
        this.cargando.set(false);
      },
    });
  }
}
