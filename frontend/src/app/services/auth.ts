import { Injectable, inject, signal } from '@angular/core';
import { finalize, tap } from 'rxjs';
import { ApiService } from './api';

export interface LoginData {
  email: string;
  password: string;
}

export interface RegistroData {
  nombre: string;
  email: string;
  password: string;
  telefono?: string;
  fecha_nacimiento?: string;
}

export interface UsuarioResponse {
  id: number;
  nombre: string;
  email: string;
  telefono: string | null;
  es_admin: boolean;
  email_verificado: boolean;
  created_at: string;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private api = inject(ApiService);

  usuario = signal<UsuarioResponse | null>(null);

  /** false mientras se consulta /me al cargar la web (evita mostrar "inicia sesión" por un instante) */
  sesionLista = signal(false);

  /** Resuelve cuando la verificación inicial de /me termina */
  autenticacionLista: Promise<void>;

  private autenticacionResolve!: () => void;

  constructor() {
    this.autenticacionLista = new Promise(resolve => {
      this.autenticacionResolve = resolve;
    });
    this.cargarUsuario();
  }

  private cargarUsuario() {
    this.api.get<UsuarioResponse>('/api/auth/me').subscribe({
      next: res => {
        this.usuario.set(res);
        this.sesionLista.set(true);
        this.autenticacionResolve();
      },
      error: () => {
        this.usuario.set(null);
        this.sesionLista.set(true);
        this.autenticacionResolve();
      },
    });
  }

  get usuarioId(): number | null {
    return this.usuario()?.id ?? null;
  }

  get nombre(): string | null {
    return this.usuario()?.nombre ?? null;
  }

  get email(): string | null {
    return this.usuario()?.email ?? null;
  }

  get esAdmin(): boolean {
    return this.usuario()?.es_admin ?? false;
  }

  get estaAutenticado(): boolean {
    return this.usuario() !== null;
  }

  registro(datos: RegistroData) {
    return this.api.post<UsuarioResponse>('/api/auth/registro', datos);
  }

  login(datos: LoginData) {
    return this.api.post<UsuarioResponse>('/api/auth/login', datos).pipe(
      tap(res => this.usuario.set(res)),
    );
  }

  /** Confirma el correo con el token del enlace y deja la sesión iniciada. */
  verificarEmail(token: string) {
    return this.api.post<UsuarioResponse>('/api/auth/verificar-email', { token }).pipe(
      tap(res => this.usuario.set(res)),
    );
  }

  reenviarVerificacion(email: string) {
    return this.api.post<{ mensaje: string }>('/api/auth/reenviar-verificacion', { email });
  }

  /** Pide el correo para crear una contraseña nueva. La respuesta es la misma exista o no la cuenta. */
  olvidePassword(email: string) {
    return this.api.post<{ mensaje: string }>('/api/auth/olvide-password', { email });
  }

  /** Pone la contraseña nueva con el enlace del correo y deja la sesión iniciada. */
  restablecerPassword(token: string, password: string) {
    return this.api.post<UsuarioResponse>('/api/auth/restablecer-password', { token, password }).pipe(
      tap(res => this.usuario.set(res)),
    );
  }

  actualizarPerfil(datos: { nombre: string; telefono: string | null }) {
    return this.api.put<UsuarioResponse>('/api/auth/me', datos).pipe(
      tap(res => this.usuario.set(res)),
    );
  }

  /** Cambia la contraseña; esta sesión sigue y las de otros dispositivos se cierran. */
  cambiarPassword(password_actual: string, password_nueva: string) {
    return this.api.post<UsuarioResponse>('/api/auth/cambiar-password', { password_actual, password_nueva }).pipe(
      tap(res => this.usuario.set(res)),
    );
  }

  logout() {
    this.api.post('/api/auth/logout', {}).pipe(
      finalize(() => this.usuario.set(null)),
    ).subscribe({
      error: () => console.error('Error al cerrar sesión'),
    });
  }
}
