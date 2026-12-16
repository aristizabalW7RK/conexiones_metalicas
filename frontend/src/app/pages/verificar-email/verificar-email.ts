import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth';

type Estado = 'verificando' | 'exito' | 'error';

/** Destino del enlace del correo de confirmación: /verificar-email?token=... */
@Component({
  selector: 'app-verificar-email',
  imports: [RouterLink, FormsModule],
  templateUrl: './verificar-email.html',
  styleUrl: './verificar-email.css',
})
export class VerificarEmail {
  private authService = inject(AuthService);
  private route = inject(ActivatedRoute);

  estado = signal<Estado>('verificando');
  nombre = signal('');
  error = signal('');

  email = signal('');
  reenviando = signal(false);
  reenvioMensaje = signal('');

  constructor() {
    const token = this.route.snapshot.queryParamMap.get('token');
    if (!token) {
      this.mostrarError('El enlace está incompleto. Ábrelo de nuevo desde el correo o pide uno nuevo.');
      return;
    }
    this.authService.verificarEmail(token).subscribe({
      next: usuario => {
        this.nombre.set(usuario.nombre.split(' ')[0]);
        this.estado.set('exito');
      },
      error: err => this.mostrarError(err.error?.detail || 'No pudimos confirmar tu correo.'),
    });
  }

  private mostrarError(mensaje: string) {
    this.error.set(mensaje);
    this.estado.set('error');
  }

  reenviar() {
    if (!this.email()) return;
    this.reenviando.set(true);
    this.authService.reenviarVerificacion(this.email()).subscribe({
      next: res => {
        this.reenvioMensaje.set(res.mensaje);
        this.reenviando.set(false);
      },
      error: err => {
        this.reenvioMensaje.set(err.error?.detail || 'No se pudo reenviar. Intenta en unos minutos.');
        this.reenviando.set(false);
      },
    });
  }
}
