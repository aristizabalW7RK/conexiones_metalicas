import { Component, computed, input } from '@angular/core';

const REGLAS: { texto: string; falta: string; cumple: (pw: string) => boolean }[] = [
  { texto: '8+ caracteres', falta: 'mínimo 8 caracteres', cumple: pw => pw.length >= 8 },
  { texto: '1 mayúscula', falta: 'una mayúscula', cumple: pw => /[A-Z]/.test(pw) },
  { texto: '1 minúscula', falta: 'una minúscula', cumple: pw => /[a-z]/.test(pw) },
  { texto: '1 número', falta: 'un número', cumple: pw => /\d/.test(pw) },
  { texto: '1 símbolo', falta: 'un símbolo (!@#$…)', cumple: pw => /[!@#$%^&*()_\-+=[\]{}|;:'",.<>?/\\~`]/.test(pw) },
];

/** Lo que le falta a la contraseña para ser válida (mismas reglas que el servidor). */
export function faltantesPassword(pw: string): string[] {
  return REGLAS.filter(r => !r.cumple(pw)).map(r => r.falta);
}

/** Lista de requisitos que se marcan a medida que se escribe la contraseña. */
@Component({
  selector: 'app-requisitos-password',
  template: `
    <ul class="requisitos" aria-label="Requisitos de la contraseña">
      @for (r of estado(); track r.texto) {
        <li [class.cumplido]="r.ok" [class.incumplido]="!r.ok && password()">{{ r.texto }}</li>
      }
    </ul>
  `,
  styles: `
    .requisitos {
      list-style: none; padding: 0; margin: 0.4rem 0 0;
      display: flex; flex-wrap: wrap; gap: 0.3rem 0.8rem; font-size: 0.75rem;
    }
    li { color: var(--text-secondary); transition: color 0.2s; }
    li::before { content: '○ '; }
    li.cumplido { color: var(--exito); }
    li.cumplido::before { content: '● '; }
    li.incumplido { color: var(--acento); }
  `,
})
export class RequisitosPassword {
  password = input('');
  estado = computed(() => REGLAS.map(r => ({ texto: r.texto, ok: r.cumple(this.password()) })));
}
