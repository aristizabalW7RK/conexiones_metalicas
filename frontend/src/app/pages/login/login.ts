import { Component, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { AuthService } from '../../services/auth';

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

@Component({
  selector: 'app-login',
  imports: [RouterLink, FormsModule],
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class Login {
  private authService = inject(AuthService);
  private router = inject(Router);
  private route = inject(ActivatedRoute);

  email = signal('');
  password = signal('');
  error = signal('');
  cargando = signal(false);
  correoSinConfirmar = signal(false);
  reenvioMensaje = signal('');
  reenviando = signal(false);

  /** Ruta a la que volver tras ingresar (solo rutas internas, nunca otro dominio). */
  private get volver(): string {
    const v = this.route.snapshot.queryParamMap.get('volver') ?? '/';
    return v.startsWith('/') && !v.startsWith('//') ? v : '/';
  }

  iniciarSesion() {
    if (!this.email() || !this.password()) {
      this.error.set('Todos los campos son obligatorios');
      return;
    }
    if (!EMAIL_RE.test(this.email())) {
      this.error.set('El correo electrónico no es válido');
      return;
    }
    this.cargando.set(true);
    this.error.set('');
    this.correoSinConfirmar.set(false);
    this.reenvioMensaje.set('');
    this.authService.login({ email: this.email(), password: this.password() }).subscribe({
      next: () => this.router.navigateByUrl(this.volver),
      error: err => {
        this.correoSinConfirmar.set(err.status === 403);
        this.error.set(err.error?.detail || 'Error al iniciar sesión');
        this.cargando.set(false);
      },
    });
  }

  reenviarCorreo() {
    this.reenviando.set(true);
    this.authService.reenviarVerificacion(this.email()).subscribe({
      next: res => {
        this.reenvioMensaje.set(res.mensaje);
        this.reenviando.set(false);
      },
      error: err => {
        this.reenvioMensaje.set(err.error?.detail || 'No se pudo reenviar el correo. Intenta más tarde.');
        this.reenviando.set(false);
      },
    });
  }
}
