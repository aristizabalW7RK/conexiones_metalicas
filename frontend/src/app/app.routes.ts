import { Routes } from '@angular/router';
import { Inicio } from './pages/inicio/inicio';
import { authGuard } from './guards/auth.guard';
import { adminGuard } from './guards/admin.guard';

export const routes: Routes = [
  { path: '', component: Inicio },
  { path: 'portafolio', loadComponent: () => import('./pages/portafolio/portafolio').then(m => m.Portafolio) },
  { path: 'productos', loadComponent: () => import('./pages/productos/productos').then(m => m.Productos) },
  { path: 'productos/:id', loadComponent: () => import('./pages/producto-detalle/producto-detalle').then(m => m.ProductoDetalle) },
  { path: 'carrito', loadComponent: () => import('./pages/carrito/carrito').then(m => m.Carrito) },
  { path: 'cotizacion', loadComponent: () => import('./pages/cotizacion/cotizacion').then(m => m.Cotizacion) },
  { path: 'login', loadComponent: () => import('./pages/login/login').then(m => m.Login) },
  { path: 'registro', loadComponent: () => import('./pages/registro/registro').then(m => m.Registro) },
  { path: 'verificar-email', loadComponent: () => import('./pages/verificar-email/verificar-email').then(m => m.VerificarEmail) },
  { path: 'olvide-password', loadComponent: () => import('./pages/olvide-password/olvide-password').then(m => m.OlvidePassword) },
  { path: 'restablecer-password', loadComponent: () => import('./pages/restablecer-password/restablecer-password').then(m => m.RestablecerPassword) },
  { path: 'perfil', loadComponent: () => import('./pages/perfil/perfil').then(m => m.Perfil), canActivate: [authGuard] },
  { path: 'mis-cotizaciones', loadComponent: () => import('./pages/mis-cotizaciones/mis-cotizaciones').then(m => m.MisCotizaciones), canActivate: [authGuard] },
  { path: 'mis-pedidos', loadComponent: () => import('./pages/mis-pedidos/mis-pedidos').then(m => m.MisPedidos), canActivate: [authGuard] },
  { path: 'admin', loadComponent: () => import('./pages/admin/admin').then(m => m.Admin), canActivate: [adminGuard] },
  { path: 'admin/productos', loadComponent: () => import('./pages/admin-productos/admin-productos').then(m => m.AdminProductos), canActivate: [adminGuard] },
  { path: 'admin/portafolio', loadComponent: () => import('./pages/admin-portafolio/admin-portafolio').then(m => m.AdminPortafolio), canActivate: [adminGuard] },
  { path: 'admin/cotizaciones', loadComponent: () => import('./pages/admin-cotizaciones/admin-cotizaciones').then(m => m.AdminCotizaciones), canActivate: [adminGuard] },
  { path: 'admin/pedidos', loadComponent: () => import('./pages/admin-pedidos/admin-pedidos').then(m => m.AdminPedidos), canActivate: [adminGuard] },
  { path: '**', loadComponent: () => import('./pages/no-encontrado/no-encontrado').then(m => m.NoEncontrado) }
];
