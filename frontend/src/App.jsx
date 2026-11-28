import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import './App.css'

import CatalogPage from './pages/CatalogPage'
import CartPage from './pages/CartPage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import OrderPage from './pages/OrderPage'
import OrdersPage from './pages/OrdersPage'
import ProfilePage from './pages/ProfilePage'

// --- Базовый layout ---

function Header() {
  return (
    <header className="header">
      <div className="container header-inner">
        <a href="/" className="logo">
          RegionShop
        </a>
        <nav className="nav">
          <a href="/catalog">Каталог</a>
          <a href="/cart">Корзина</a>
        </nav>
      </div>
    </header>
  )
}

function Footer() {
  return (
    <footer className="footer">
      <div className="container">
        <p>&copy; {new Date().getFullYear()} RegionShop</p>
      </div>
    </footer>
  )
}

// --- App ---

export default function App() {
  return (
    <BrowserRouter>
      <div className="app">
        <Header />
        <main className="container main">
          <Routes>
            <Route path="/" element={<Navigate to="/catalog" replace />} />
            <Route path="/catalog" element={<CatalogPage />} />
            <Route path="/cart" element={<CartPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/order/:id" element={<OrderPage />} />
            <Route path="/orders" element={<OrdersPage />} />
            <Route path="/profile" element={<ProfilePage />} />
          </Routes>
        </main>
        <Footer />
      </div>
    </BrowserRouter>
  )
}
