/** Textos de los estados de una cotización, para el cliente y para el panel. */
export const ESTADOS_COTIZACION = ['nueva', 'en_revision', 'respondida', 'cerrada'] as const;

export type EstadoCotizacion = (typeof ESTADOS_COTIZACION)[number];

const ETIQUETAS: Record<EstadoCotizacion, string> = {
  nueva: 'Nueva',
  en_revision: 'En revisión',
  respondida: 'Respondida',
  cerrada: 'Cerrada',
};

/** Lo que ve el cliente en "Mis cotizaciones". */
const PARA_CLIENTE: Record<EstadoCotizacion, { etiqueta: string; detalle: string }> = {
  nueva: { etiqueta: 'Recibida', detalle: 'Recibimos tu solicitud. Pronto la revisaremos.' },
  en_revision: { etiqueta: 'En revisión', detalle: 'Estamos revisando tu solicitud para darte un precio.' },
  respondida: { etiqueta: 'Respondida', detalle: 'Ya te contactamos. Revisa tu WhatsApp o tu correo.' },
  cerrada: { etiqueta: 'Cerrada', detalle: 'Esta solicitud está cerrada.' },
};

export function etiquetaEstado(estado: string): string {
  return ETIQUETAS[estado as EstadoCotizacion] ?? estado;
}

export function estadoParaCliente(estado: string) {
  return PARA_CLIENTE[estado as EstadoCotizacion] ?? { etiqueta: estado, detalle: '' };
}

/** Enlace de WhatsApp a un número guardado como +57XXXXXXXXXX, con mensaje opcional. */
export function enlaceWhatsapp(telefono: string, mensaje = ''): string {
  const numero = telefono.replace(/\D/g, '');
  return `https://wa.me/${numero}` + (mensaje ? `?text=${encodeURIComponent(mensaje)}` : '');
}
