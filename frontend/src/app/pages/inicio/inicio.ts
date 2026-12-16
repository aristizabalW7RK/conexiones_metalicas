import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { TemaService } from '../../services/tema';
import { Categoria, PortafolioService } from '../../services/portafolio';

/** Icono según palabras del nombre de la categoría; las nuevas usan uno genérico. */
const ICONOS: [RegExp, string][] = [
  [/baranda|pasamanos/i, '🔩'],
  [/reja/i, '🛡️'],
  [/puerta|port[oó]n/i, '🚪'],
  [/estructura|cubierta|techo/i, '🏗️'],
  [/ampliaci|construcci|mezzanin|entrepiso/i, '🏠'],
  [/ventana/i, '🪟'],
  [/escalera/i, '🪜'],
  [/soldadura/i, '🔥'],
  [/otro|art[ií]stic|dise[nñ]o/i, '🎨'],
];

@Component({
  selector: 'app-inicio',
  imports: [RouterLink],
  templateUrl: './inicio.html',
  styleUrl: './inicio.css',
})
export class Inicio {
  temaService = inject(TemaService);
  private portafolioService = inject(PortafolioService);

  servicios = signal<Categoria[]>([]);
  cargandoServicios = signal(true);

  constructor() {
    this.portafolioService.obtenerCategorias().subscribe({
      next: cats => {
        this.servicios.set(cats);
        this.cargandoServicios.set(false);
      },
      error: () => this.cargandoServicios.set(false),
    });
  }

  icono(nombre: string): string {
    return ICONOS.find(([re]) => re.test(nombre))?.[1] ?? '🔧';
  }
}
