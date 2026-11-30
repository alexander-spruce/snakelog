import { useEffect, useState } from 'react'
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { api, getToken, setToken } from './api'
import Alerts from './pages/Alerts'
import ArticleEdit from './pages/ArticleEdit'
import ArticleView from './pages/ArticleView'
import ForgotPassword from './pages/ForgotPassword'
import Knowledge from './pages/Knowledge'
import Login from './pages/Login'
import Moderation from './pages/Moderation'
import MyArticles from './pages/MyArticles'
import Profile from './pages/Profile'
import ResetPassword from './pages/ResetPassword'
import SnakeDetail from './pages/SnakeDetail'
import Snakes from './pages/Snakes'
import Vet from './pages/Vet'
import AdminCategories from './pages/AdminCategories'
import Forum from './pages/Forum'
import ForumCategory from './pages/ForumCategory'
import ForumThread from './pages/ForumThread'
import ProductView from './pages/ProductView'
import Products from './pages/Products'
import AdminRules from './pages/AdminRules'
import AdminSpecies from './pages/AdminSpecies'
import AdminUsers from './pages/AdminUsers'

function Layout({ children, isPublic = false }) {
  const navigate = useNavigate()
  const location = useLocation()
  const [unread, setUnread] = useState(0)
  const [role, setRole] = useState('')
  const loggedIn = !!getToken()

  useEffect(() => {
    if (!loggedIn) return
    api('/auth/me').then((u) => setRole(u.role)).catch(() => {})
    const load = () => api('/alerts/unread-count').then((r) => setUnread(r.count)).catch(() => {})
    load()
    window.addEventListener('alerts-changed', load)
    return () => window.removeEventListener('alerts-changed', load)
  }, [loggedIn, location.pathname])

  if (!loggedIn && !isPublic) return <Navigate to="/login" replace />

  const logout = () => {
    setToken(null)
    navigate('/login')
  }
  return (
    <>
      <header className="top">
        <Link to={loggedIn ? '/' : '/knowledge'} className="brand">🐍 SnakeLog</Link>
        <nav className="row">
          <Link to="/knowledge" className="navlink">Wiedza</Link>
          <Link to="/forum" className="navlink">Forum</Link>
          <Link to="/products" className="navlink">Produkty</Link>
          {loggedIn ? (
            <>
              <Link to="/alerts" className="navlink">
                Alerty{unread > 0 && <span className="count">{unread}</span>}
              </Link>
              {(role === 'moderator' || role === 'admin') && (
                <Link to="/moderation" className="navlink">Moderacja</Link>
              )}
              {role === 'admin' && (
                <>
                  <Link to="/admin/users" className="navlink">Konta</Link>
                  <Link to="/admin/species" className="navlink">Gatunki</Link>
                  <Link to="/admin/rules" className="navlink">Reguły</Link>
                  <Link to="/admin/categories" className="navlink">Kategorie</Link>
                </>
              )}
              <Link to="/profile" className="navlink">Profil</Link>
              <button onClick={logout}>Wyloguj</button>
            </>
          ) : (
            <Link to="/login" className="navlink">Zaloguj się</Link>
          )}
        </nav>
      </header>
      <main>{children}</main>
    </>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route path="/" element={<Layout><Snakes /></Layout>} />
        <Route path="/snakes/:id" element={<Layout><SnakeDetail /></Layout>} />
        <Route path="/snakes/:id/vet" element={<Layout><Vet /></Layout>} />
        <Route path="/alerts" element={<Layout><Alerts /></Layout>} />
        <Route path="/profile" element={<Layout><Profile /></Layout>} />
        <Route path="/knowledge" element={<Layout isPublic><Knowledge /></Layout>} />
        <Route path="/knowledge/new" element={<Layout><ArticleEdit /></Layout>} />
        <Route path="/knowledge/mine" element={<Layout><MyArticles /></Layout>} />
        <Route path="/knowledge/:id" element={<Layout isPublic><ArticleView /></Layout>} />
        <Route path="/knowledge/:id/edit" element={<Layout><ArticleEdit /></Layout>} />
        <Route path="/moderation" element={<Layout><Moderation /></Layout>} />
        <Route path="*" element={<Navigate to="/" replace />} />
        <Route path="/forum" element={<Layout isPublic><Forum /></Layout>} />
        <Route path="/forum/categories/:id" element={<Layout isPublic><ForumCategory /></Layout>} />
        <Route path="/forum/threads/:id" element={<Layout isPublic><ForumThread /></Layout>} />
        <Route path="/admin/categories" element={<Layout><AdminCategories /></Layout>} />
        <Route path="/products" element={<Layout isPublic><Products /></Layout>} />
        <Route path="/products/:id" element={<Layout isPublic><ProductView /></Layout>} />
        <Route path="/admin/users" element={<Layout><AdminUsers /></Layout>} />
        <Route path="/admin/species" element={<Layout><AdminSpecies /></Layout>} />
        <Route path="/admin/rules" element={<Layout><AdminRules /></Layout>} />
      </Routes>
    </BrowserRouter>
  )
}