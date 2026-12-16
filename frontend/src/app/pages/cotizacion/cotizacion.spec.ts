import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { signal } from '@angular/core';
import { of } from 'rxjs';

import { Cotizacion } from './cotizacion';
import { CotizacionService } from '../../services/cotizacion';
import { TemaService } from '../../services/tema';
import { AuthService, UsuarioResponse } from '../../services/auth';
import { PortafolioService } from '../../services/portafolio';

const USUARIO: UsuarioResponse = {
  id: 7,
  nombre: 'Ana María',
  email: 'ana@example.com',
  telefono: '+573001112222',
  es_admin: false,
  email_verificado: true,
  created_at: '',
};

async function montar(usuario: UsuarioResponse | null) {
  await TestBed.configureTestingModule({
    imports: [Cotizacion],
    providers: [
      provideRouter([]),
      TemaService,
      { provide: CotizacionService, useValue: { crear: () => of({}) } },
      {
        provide: PortafolioService,
        useValue: {
          obtenerCategorias: () => of([
            { id: 1, nombre: 'Barandas', descripcion: null },
            { id: 9, nombre: 'Ampliaciones', descripcion: null },
          ]),
        },
      },
      { provide: AuthService, useValue: { usuario: signal(usuario), sesionLista: signal(true) } },
    ],
  }).compileComponents();
  const fixture: ComponentFixture<Cotizacion> = TestBed.createComponent(Cotizacion);
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.detectChanges();
  return fixture;
}

describe('Cotizacion', () => {
  it('sin sesión pide crear cuenta o ingresar, y no muestra el formulario', async () => {
    const fixture = await montar(null);
    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('.cotizacion-requiere-cuenta')).toBeTruthy();
    expect(el.querySelector('form')).toBeNull();
  });

  it('con sesión muestra el formulario con las categorías y los datos de la cuenta', async () => {
    const fixture = await montar(USUARIO);
    const el: HTMLElement = fixture.nativeElement;
    const opciones = Array.from(el.querySelectorAll('select option')).map(o => o.textContent?.trim());
    expect(opciones).toContain('Ampliaciones');
    expect(el.querySelector('.cotizacion-cuenta')?.textContent).toContain('ana@example.com');
    expect(fixture.componentInstance.telefonoDigitos()).toBe('3001112222');
  });
});
