import { formatearPesos, formatearTelefono, mensajeError } from './formato';

describe('formato', () => {
  it('formatea pesos colombianos sin decimales', () => {
    expect(formatearPesos('1250000.00')).toBe('$1.250.000');
    expect(formatearPesos(42500.5)).toBe('$42.501');
    expect(formatearPesos('0')).toBe('$0');
  });

  it('formatea el celular', () => {
    expect(formatearTelefono('3001112222')).toBe('300 111 2222');
  });

  it('lee errores del API, también los de validación', () => {
    expect(mensajeError({ error: { detail: 'Sin stock' } }, 'x')).toBe('Sin stock');
    expect(mensajeError({ error: { detail: [{ msg: 'Value error, Escribe la dirección' }] } }, 'x')).toBe('Escribe la dirección');
    expect(mensajeError({}, 'Por defecto')).toBe('Por defecto');
  });
});
