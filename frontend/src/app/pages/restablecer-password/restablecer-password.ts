import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth';
import { RequisitosPassword, faltantesPassword } from '../../components/requisitos-password/requisitos-password';
import { mensajeError } from '../../utils/formato';

@Component({
  selector: 'app-restablecer-password',
  imports: [FormsModule, RouterLink, RequisitosPassword],
  templateUrl: './restablecer-password.html',
  styleUrls: ['../verificar-email/verificar-email.css', '../olvide-password/olvide-password.css'],
})
export class RestablecerPassword {
  auth = inject(AuthService);
  private token = inject(ActivatedRoute).snapshot.queryParamMap.get('token') ?? '';

  password = signal('');
  confirmacion = signal('');
  enviando = signal(false);
  listo = signal(false);
  error = signal('');
  /** El enlace no sirve: falta el token o el servidor lo rechazó */
  enlaceInvalido = signal(!this.token);
  nombre = computed(() => this.auth.usuario()?.nombre.split(' ')[0] ?? '');

  guardar() {
    const faltan = faltantesPassword(this.password());
    if (faltan.length) {
      this.error.set(`A la contraseña le falta: ${faltan.join(', ')}.`);
      return;
    }
    if (this.password() !== this.confirmacion()) {
      this.error.set('Las contraseñas no coinciden.');
      return;
    }
    this.error.set('');
    this.enviando.set(true);
    this.auth.restablecerPassword(this.token, this.password()).subscribe({
      next: () => {
        this.enviando.set(false);
        this.listo.set(true);
      },
      error: err => {
        this.enviando.set(false);
        if (err.status === 400) this.enlaceInvalido.set(true);
        this.error.set(mensajeError(err, 'No pudimos cambiar la contraseña. Intenta de nuevo.'));
      },
    });
  }
}
