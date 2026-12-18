export const ESTADOS_PEDIDO = ['pendiente', 'confirmado', 'pagado', 'enviado', 'entregado', 'cancelado'] as const;
export type EstadoPedido = (typeof ESTADOS_PEDIDO)[number];

const ESTADOS: Record<EstadoPedido, { etiqueta: string; detalle: string }> = {
  pendiente: { etiqueta: 'Pendiente', detalle: 'Recibimos tu pedido. Te escribiremos para coordinar el pago y la entrega.' },
  confirmado: { etiqueta: 'Confirmado', detalle: 'Confirmamos tu pedido. Estamos esperando el pago.' },
  pagado: { etiqueta: 'Pagado', detalle: 'Recibimos tu pago. Estamos preparando tu pedido.' },
  enviado: { etiqueta: 'Enviado', detalle: 'Tu pedido va en camino o está listo para recoger.' },
  entregado: { etiqueta: 'Entregado', detalle: '¡Tu pedido fue entregado! Gracias por tu compra.' },
  cancelado: { etiqueta: 'Cancelado', detalle: 'Este pedido fue cancelado.' },
};

export function estadoPedido(estado: string) {
  return ESTADOS[estado as EstadoPedido] ?? { etiqueta: estado, detalle: '' };
}

export const ENTREGAS: Record<string, string> = {
  domicilio: 'Envío a domicilio',
  recoger: 'Recoger en el taller',
};
