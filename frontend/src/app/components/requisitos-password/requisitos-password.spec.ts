import { faltantesPassword } from './requisitos-password';

describe('faltantesPassword', () => {
  it('usa las mismas reglas que el servidor', () => {
    expect(faltantesPassword('Clave123!')).toEqual([]);
    expect(faltantesPassword('clave')).toEqual(['mínimo 8 caracteres', 'una mayúscula', 'un número', 'un símbolo (!@#$…)']);
    expect(faltantesPassword('CLAVE1234#')).toEqual(['una minúscula']);
  });
});
