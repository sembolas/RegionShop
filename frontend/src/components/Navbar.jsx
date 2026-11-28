import { Link, NavLink } from 'react-router-dom'

export default function Navbar() {
  return (
    <header className="header">
      <div className="container header-inner">
        <Link to="/" className="logo">
          RegionShop
        </Link>
        <nav className="nav">
          <NavLink to="/catalog">Каталог</NavLink>
          <NavLink to="/cart">Корзина</NavLink>
          <NavLink to="/orders">Заказы</NavLink>
          <NavLink to="/profile">Профиль</NavLink>
        </nav>
        <nav className="nav nav-auth">
          <NavLink to="/login">Вход</NavLink>
          <NavLink to="/register">Регистрация</NavLink>
        </nav>
      </div>
    </header>
  )
}
