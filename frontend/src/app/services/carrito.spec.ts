import { TestBed } from '@angular/core/testing';
import { CarritoService } from './carrito';
import { Producto } from './productos';

function producto(id: number, extra: Partial<Producto> = {}): Producto {
  return {
    id, nombre: `Producto ${id}`, descripcion: null, referencia: null, precio: '15000.00',
    stock: 3, disponible: true, imagen_url: null, imagenes: [], created_at: '', ...extra,
  };
}

describe('CarritoService', () => {
  let carrito: CarritoService;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({});
    carrito = TestBed.inject(CarritoService);
  });

  it('agrega sin pasar del stock y suma el total', () => {
    expect(carrito.agregar(producto(1), 2)).toBe(2);
    expect(carrito.agregar(producto(1), 5)).toBe(1);
    expect(carrito.agregar(producto(1), 1)).toBe(0);
    carrito.agregar(producto(2, { precio: '1000' }), 1);
    expect(carrito.cantidadTotal()).toBe(4);
    expect(carrito.total()).toBe(3 * 15000 + 1000);
  });

  it('no agrega productos agotados', () => {
    expect(carrito.agregar(producto(1, { stock: 0 }))).toBe(0);
    expect(carrito.items()).toEqual([]);
  });

  it('limita la cantidad entre 1 y el stock', () => {
    carrito.agregar(producto(1), 1);
    carrito.cambiarCantidad(1, 10);
    expect(carrito.cantidadDe(1)).toBe(3);
    carrito.cambiarCantidad(1, 0);
    expect(carrito.cantidadDe(1)).toBe(1);
  });

  it('sincroniza con el catálogo: precio nuevo, menos stock y productos retirados', () => {
    carrito.agregar(producto(1), 3);
    carrito.agregar(producto(2), 1);
    carrito.sincronizar([producto(1, { precio: '20000', stock: 2 })]);
    const [uno, dos] = carrito.items();
    expect(uno.precio).toBe(20000);
    expect(uno.cantidad).toBe(2);
    expect(dos.disponible).toBe(false);
    expect(carrito.total()).toBe(40000);
  });

  it('se guarda en el navegador', () => {
    carrito.agregar(producto(1), 2);
    TestBed.tick();
    expect(JSON.parse(localStorage.getItem('carrito')!)[0].cantidad).toBe(2);
  });
});
