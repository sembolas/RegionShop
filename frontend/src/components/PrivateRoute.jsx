import { Navigate, Outlet, useLocation } from 'react-router-dom'

// Ключ, под которым сохраняется access-токен JWT (см. задачу 7.8)
export const ACCESS_TOKEN_KEY = 'access_token'

export default function PrivateRoute() {
  const location = useLocation()
  const token = localStorage.getItem(ACCESS_TOKEN_KEY)

  if (!token) {
    // Запоминаем исходный маршрут, чтобы вернуть пользователя после входа
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  return <Outlet />
}
