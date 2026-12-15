// La API vive en el mismo dominio que el frontend: en producción Vercel enruta /api a la
// función de Python, y en desarrollo `ng serve` la redirige a localhost:8000 (proxy.conf.json).
export const environment = {
  apiUrl: '',
};
