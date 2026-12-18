import { Component, DOCUMENT, HostListener, OnDestroy, OnInit, inject, input, model, output } from '@angular/core';

/** Visor de imágenes a pantalla completa: flechas, teclado (← → Esc) y deslizar en el celular. */
@Component({
  selector: 'app-visor-imagenes',
  template: `
    <div class="visor" role="dialog" aria-modal="true" [attr.aria-label]="titulo()" (click)="cerrar.emit()">
      <button class="visor-cerrar" type="button" aria-label="Cerrar" (click)="cerrar.emit()">✕</button>
      @if (imagenes().length > 1) {
        <button class="visor-nav visor-prev" type="button" aria-label="Imagen anterior"
          (click)="$event.stopPropagation(); mover(-1)">‹</button>
        <button class="visor-nav visor-next" type="button" aria-label="Imagen siguiente"
          (click)="$event.stopPropagation(); mover(1)">›</button>
      }
      <img class="visor-img" [src]="imagenes()[indice()]" [alt]="titulo() + ' — imagen ' + (indice() + 1)"
        (click)="$event.stopPropagation()" (touchstart)="inicioToque($event)" (touchend)="finToque($event)" />
      @if (imagenes().length > 1) {
        <div class="visor-contador">{{ indice() + 1 }} / {{ imagenes().length }}</div>
      }
    </div>
  `,
  styles: `
    .visor {
      position: fixed; inset: 0; z-index: 9999; background: rgba(0, 0, 0, 0.92);
      display: flex; align-items: center; justify-content: center; padding: 3rem 1rem;
    }
    .visor-img { max-width: 92vw; max-height: 86vh; object-fit: contain; border-radius: 4px; touch-action: pan-y; }
    .visor-cerrar {
      position: fixed; top: 1rem; right: 1.2rem; background: none; border: none; color: #fff;
      font-size: 2.2rem; cursor: pointer; opacity: 0.8;
    }
    .visor-cerrar:hover { opacity: 1; }
    .visor-nav {
      position: fixed; top: 50%; transform: translateY(-50%); background: rgba(255, 255, 255, 0.12);
      border: none; color: #fff; font-size: 2.8rem; line-height: 1; padding: 0.4rem 0.9rem;
      cursor: pointer; border-radius: 6px;
    }
    .visor-nav:hover { background: rgba(255, 255, 255, 0.25); }
    .visor-prev { left: 1rem; }
    .visor-next { right: 1rem; }
    .visor-contador {
      position: fixed; bottom: 1.2rem; left: 50%; transform: translateX(-50%);
      color: #fff; font-size: 0.9rem; opacity: 0.8;
    }
    @media (max-width: 600px) {
      .visor-nav { font-size: 2rem; padding: 0.3rem 0.6rem; }
      .visor-prev { left: 0.3rem; }
      .visor-next { right: 0.3rem; }
    }
  `,
})
export class VisorImagenes implements OnInit, OnDestroy {
  private documento = inject(DOCUMENT);

  imagenes = input.required<string[]>();
  titulo = input('Imagen');
  indice = model(0);
  cerrar = output<void>();

  private toqueX = 0;

  ngOnInit() {
    this.documento.body.style.overflow = 'hidden';
  }

  ngOnDestroy() {
    this.documento.body.style.overflow = '';
  }

  mover(paso: number) {
    const n = this.imagenes().length;
    if (n > 1) this.indice.set((this.indice() + paso + n) % n);
  }

  @HostListener('document:keydown', ['$event'])
  teclado(e: KeyboardEvent) {
    if (e.key === 'Escape') this.cerrar.emit();
    else if (e.key === 'ArrowLeft') this.mover(-1);
    else if (e.key === 'ArrowRight') this.mover(1);
  }

  inicioToque(e: TouchEvent) {
    this.toqueX = e.changedTouches[0].clientX;
  }

  finToque(e: TouchEvent) {
    const dx = e.changedTouches[0].clientX - this.toqueX;
    if (Math.abs(dx) > 50) this.mover(dx < 0 ? 1 : -1);
  }
}
