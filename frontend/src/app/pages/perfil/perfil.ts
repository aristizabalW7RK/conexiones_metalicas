import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth';
import { RequisitosPassword, faltantesPassword } from '../../components/requisitos-password/requisitos-password';
import { formatearTelefono, mensajeError } from '../../utils/formato';

@Component({
  selector: 'app-perfil',
  imports: [FormsModule, RouterLink, RequisitosPassword],
  templateUrl: './perfil.html',
  styleUrl: './perfil.css',
})
export class Perfil {
  authService = inject(AuthService);

  // Datos
  nombre = signal(this.authService.usuario()?.nombre ?? '');
  telefono = signal(formatearTelefono((this.authService.usuario()?.telefono ?? '').replace(/\D/g, '').slice(-10)));
  guardandoDatos = signal(false);
  datosMensaje = signal('');
  datosError = signal('');

  // Contraseña
  actual = signal('');
  nueva = signal('');
  confirmacion = signal('');
  guardandoPassword = signal(false);
  passwordMensaje = signal('');
  passwordError = signal('');

  onTelefono(event: Event) {
    const input = event.target as HTMLInputElement;
    const digitos = input.value.replace(/\D/g, '').slice(0, 10);
    this.telefono.set(formatearTelefono(digitos));
    input.value = this.telefono();
  }

  guardarDatos() {
    this.datosMensaje.set('');
    this.datosError.set('');
    const nombre = this.nombre().trim().replace(/\s+/g, ' ');
    const digitos = this.telefono().replace(/\D/g, '');
    if (nombre.length < 2) {
      this.datosError.set('Escribe tu nombre.');
      return;
    }
    if (digitos && !/^3\d{9}$/.test(digitos)) {
      this.datosError.set('El celular debe tener 10 dígitos y empezar por 3 (ej: 300 111 1111).');
      return;
    }
    this.guardandoDatos.set(true);
    this.authService.actualizarPerfil({ nombre, telefono: digitos || null }).subscribe({
      next: u => {
        this.guardandoDatos.set(false);
        this.nombre.set(u.nombre);
        this.datosMensaje.set('Datos guardados.');
      },
      error: err => {
        this.guardandoDatos.set(false);
        this.datosError.set(mensajeError(err, 'No pudimos guardar tus datos.'));
      },
    });
  }

  cambiarPassword() {
    this.passwordMensaje.set('');
    this.passwordError.set('');
    if (!this.actual()) {
      this.passwordError.set('Escribe tu contraseña actual.');
      return;
    }
    const faltan = faltantesPassword(this.nueva());
    if (faltan.length) {
      this.passwordError.set(`A la contraseña nueva le falta: ${faltan.join(', ')}.`);
      return;
    }
    if (this.nueva() !== this.confirmacion()) {
      this.passwordError.set('Las contraseñas nuevas no coinciden.');
      return;
    }
    this.guardandoPassword.set(true);
    this.authService.cambiarPassword(this.actual(), this.nueva()).subscribe({
      next: () => {
        this.guardandoPassword.set(false);
        this.actual.set('');
        this.nueva.set('');
        this.confirmacion.set('');
        this.passwordMensaje.set('Contraseña cambiada. Cerramos tus sesiones en otros dispositivos.');
      },
      error: err => {
        this.guardandoPassword.set(false);
        this.passwordError.set(mensajeError(err, 'No pudimos cambiar la contraseña.'));
      },
    });
  }
}
