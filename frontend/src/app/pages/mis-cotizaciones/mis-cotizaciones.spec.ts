import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { MisCotizaciones } from './mis-cotizaciones';
import { CotizacionResponse, CotizacionService } from '../../services/cotizacion';

const COTIZACION: CotizacionResponse = {
  id: 12,
  nombre_cliente: 'Ana María',
  telefono: '+573001112222',
  email: 'ana@example.com',
  tipo_trabajo: 'Ampliaciones',
  descripcion: 'Ampliar el segundo piso con estructura metálica',
  direccion: 'Armenia',
  usuario_id: 7,
  estado: 'en_revision',
  created_at: '2026-12-17T15:30:00Z',
};

async function montar(cotizaciones: CotizacionResponse[]) {
  await TestBed.configureTestingModule({
    imports: [MisCotizaciones],
    providers: [provideRouter([]), { provide: CotizacionService, useValue: { mias: () => of(cotizaciones) } }],
  }).compileComponents();
  const fixture = TestBed.createComponent(MisCotizaciones);
  fixture.detectChanges();
  return fixture.nativeElement as HTMLElement;
}

describe('MisCotizaciones', () => {
  it('muestra cada cotización con su estado para el cliente', async () => {
    const el = await montar([COTIZACION]);
    expect(el.querySelector('h2')?.textContent).toContain('#12 · Ampliaciones');
    expect(el.querySelector('.estado-badge')?.textContent).toContain('En revisión');
    expect(el.textContent).toContain('Ampliar el segundo piso');
  });

  it('sin cotizaciones invita a pedir la primera', async () => {
    const el = await montar([]);
    expect(el.querySelector('.vacio')?.textContent).toContain('Aún no has solicitado ninguna cotización');
  });
});
