import { enlaceWhatsapp, estadoParaCliente, etiquetaEstado } from './estados-cotizacion';

describe('estados de cotización', () => {
  it('muestra nombres legibles', () => {
    expect(etiquetaEstado('en_revision')).toBe('En revisión');
    expect(estadoParaCliente('nueva').etiqueta).toBe('Recibida');
    expect(etiquetaEstado('otro')).toBe('otro');
  });

  it('arma el enlace de WhatsApp con el número y el mensaje', () => {
    expect(enlaceWhatsapp('+57 300-123-4567')).toBe('https://wa.me/573001234567');
    expect(enlaceWhatsapp('+573001234567', 'Hola Ana, #3')).toBe('https://wa.me/573001234567?text=Hola%20Ana%2C%20%233');
  });
});
