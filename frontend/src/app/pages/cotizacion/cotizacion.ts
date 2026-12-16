import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TemaService } from '../../services/tema';
import { CotizacionService } from '../../services/cotizacion';
import { AuthService } from '../../services/auth';
import { Categoria, PortafolioService } from '../../services/portafolio';

const DESCRIPCION_MIN = 10;
const DESCRIPCION_MAX = 2000;

function formatearTelefono(digitos: string): string {
  const d = digitos.replace(/\D/g, '').slice(0, 10);
  if (d.length <= 3) return d;
  if (d.length <= 6) return `${d.slice(0, 3)} ${d.slice(3)}`;
  return `${d.slice(0, 3)} ${d.slice(3, 6)} ${d.slice(6)}`;
}

@Component({
  selector: 'app-cotizacion',
  imports: [FormsModule, RouterLink],
  templateUrl: './cotizacion.html',
  styleUrl: './cotizacion.css',
})
export class Cotizacion {
  private cotizacionService = inject(CotizacionService);
  private portafolioService = inject(PortafolioService);
  authService = inject(AuthService);
  temaService = inject(TemaService);

  readonly descripcionMax = DESCRIPCION_MAX;

  categorias = signal<Categoria[]>([]);
  telefonoDigitos = signal('');
  telefonoFormateado = computed(() => formatearTelefono(this.telefonoDigitos()));
  telefonoCompleto = computed(() => this.telefonoDigitos().length === 10 && this.telefonoDigitos().startsWith('3'));
  direccion = signal('');
  tipoTrabajo = signal('');
  descripcion = signal('');
  error = signal('');
  cargando = signal(false);
  exitoso = signal(false);

  constructor() {
    this.portafolioService.obtenerCategorias().subscribe({
      next: cats => this.categorias.set(cats),
      error: () => this.error.set('No se pudieron cargar los tipos de trabajo. Recarga la página.'),
    });

    // Rellena el teléfono con el de la cuenta (guardado como +57XXXXXXXXXX).
    effect(() => {
      const tel = this.authService.usuario()?.telefono;
      if (tel && !this.telefonoDigitos()) this.telefonoDigitos.set(tel.replace(/\D/g, '').slice(-10));
    });
  }

  onTelefonoInput(event: Event) {
    const input = event.target as HTMLInputElement;
    const soloDigitos = input.value.replace(/\D/g, '').slice(0, 10);
    this.telefonoDigitos.set(soloDigitos);
    input.value = formatearTelefono(soloDigitos);
  }

  enviarCotizacion() {
    if (!this.telefonoCompleto()) { this.error.set('El teléfono debe ser un celular colombiano de 10 dígitos (ej: 300 111 1111)'); return; }
    if (!this.tipoTrabajo()) { this.error.set('Selecciona un tipo de trabajo'); return; }
    if (this.descripcion().trim().length < DESCRIPCION_MIN) { this.error.set(`Describe tu proyecto con al menos ${DESCRIPCION_MIN} caracteres`); return; }
    this.cargando.set(true);
    this.error.set('');
    this.exitoso.set(false);
    this.cotizacionService.crear({
      telefono: this.telefonoDigitos(),
      tipo_trabajo: this.tipoTrabajo(),
      descripcion: this.descripcion().trim(),
      direccion: this.direccion().trim() || undefined,
    }).subscribe({
      next: () => {
        this.exitoso.set(true);
        this.cargando.set(false);
        this.direccion.set('');
        this.tipoTrabajo.set('');
        this.descripcion.set('');
      },
      error: err => {
        const detalle = err.error?.detail;
        this.error.set(typeof detalle === 'string' ? detalle : 'Error al enviar la cotización');
        this.cargando.set(false);
      },
    });
  }
}
