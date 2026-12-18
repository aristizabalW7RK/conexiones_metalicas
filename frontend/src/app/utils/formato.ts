/** 1250000 -> "$1.250.000" (pesos colombianos, sin decimales). */
export function formatearPesos(valor: string | number): string {
  const n = Math.round(Number(valor) || 0);
  return '$' + n.toLocaleString('es-CO', { maximumFractionDigits: 0 });
}

/** "3001112222" -> "300 111 2222" */
export function formatearTelefono(digitos: string): string {
  const d = digitos.replace(/\D/g, '').slice(0, 10);
  if (d.length <= 3) return d;
  if (d.length <= 6) return `${d.slice(0, 3)} ${d.slice(3)}`;
  return `${d.slice(0, 3)} ${d.slice(3, 6)} ${d.slice(6)}`;
}

/** Mensaje legible de un error del API (incluye los 422 de validación). */
export function mensajeError(err: unknown, porDefecto: string): string {
  const detalle = (err as { error?: { detail?: unknown } })?.error?.detail;
  if (typeof detalle === 'string') return detalle;
  if (Array.isArray(detalle) && detalle.length) {
    const msg = String(detalle[0]?.msg ?? '');
    return msg.replace(/^Value error, /, '') || porDefecto;
  }
  return porDefecto;
}
