import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth';
import { mensajeError } from '../../utils/formato';

@Component({
  selector: 'app-olvide-password',
  imports: [FormsModule, RouterLink],
  templateUrl: './olvide-password.html',
  styleUrls: ['../verificar-email/verificar-email.css', './olvide-password.css'],
})
export class OlvidePassword {
  private auth = inject(AuthService);

  email = signal(inject(ActivatedRoute).snapshot.queryParamMap.get('email') ?? '');
  enviando = signal(false);
  enviado = signal(false);
  error = signal('');

  enviar() {
    const email = this.email().trim();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      this.error.set('Escribe un correo válido.');
      return;
    }
    this.error.set('');
    this.enviando.set(true);
    this.auth.olvidePassword(email).subscribe({
      next: () => {
        this.enviando.set(false);
        this.enviado.set(true);
      },
      error: err => {
        this.enviando.set(false);
        this.error.set(mensajeError(err, 'No pudimos enviar el correo. Intenta de nuevo.'));
      },
    });
  }
}
