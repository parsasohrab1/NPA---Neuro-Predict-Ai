import { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../services/auth'

const navigation = [
  { to: '/', label: 'Overview', icon: '📊', end: true },
  { to: '/patients', label: 'Patients', icon: '👥' },
  { to: '/predictions/new', label: 'New prediction', icon: '🔬' },
  { to: '/reports', label: 'Reports', icon: '📑' },
  { to: '/longitudinal', label: 'Longitudinal tracking', icon: '📈' },
  { to: '/population', label: 'Population analysis', icon: '🌐' },
  { to: '/models', label: 'Model management', icon: '🤖' },
  { to: '/settings', label: 'Settings', icon: '⚙️' },
]

export default function Layout() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)

  const handleLogout = () => {
    logout()
    setMenuOpen(false)
    navigate('/login')
  }

  const navContent = (
    <>
      <div className="px-6 py-6 border-b border-primary-800">
        <div className="flex items-center gap-3">
          <span className="text-3xl" aria-hidden="true">🧠</span>
          <div>
            <h1 className="text-xl font-bold tracking-tight">NeuroPredict-AI</h1>
            <p className="mt-1 text-xs text-primary-200">Clinical research dashboard</p>
          </div>
        </div>
      </div>

      <nav aria-label="Main navigation" className="flex-1 overflow-y-auto px-3 py-5 space-y-1">
        {navigation.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={() => setMenuOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-4 py-3 text-sm font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white ${isActive ? 'bg-primary-700 text-white shadow-sm' : 'text-primary-100 hover:bg-primary-800 hover:text-white'}`
            }
          >
            <span aria-hidden="true">{item.icon}</span>
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-primary-800 p-4">
        <div className="mb-3 flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary-700 font-semibold">
            {(user?.full_name || user?.username || 'U').charAt(0).toUpperCase()}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium">{user?.full_name || user?.username || 'Signed-in user'}</p>
            <p className="truncate text-xs text-primary-200">{user?.role || 'User'}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="w-full rounded-lg bg-primary-800 px-4 py-2.5 text-sm font-medium transition-colors hover:bg-primary-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
        >
          Sign out
        </button>
      </div>
    </>
  )

  return (
    <div className="min-h-screen bg-gray-50 lg:flex">
      <aside className="hidden h-screen w-64 shrink-0 flex-col bg-primary-900 text-white lg:sticky lg:top-0 lg:flex">
        {navContent}
      </aside>

      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-gray-200 bg-white px-4 shadow-sm sm:px-6 lg:hidden">
          <div className="flex items-center gap-2 font-semibold text-primary-900">
            <span aria-hidden="true">🧠</span>
            <span>NeuroPredict-AI</span>
          </div>
          <button
            type="button"
            aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={menuOpen}
            aria-controls="mobile-navigation"
            onClick={() => setMenuOpen((open) => !open)}
            className="rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary-600"
          >
            {menuOpen ? 'Close' : 'Menu'}
          </button>
        </header>

        {menuOpen && (
          <div className="fixed inset-0 z-40 lg:hidden">
            <button
              type="button"
              aria-label="Close navigation menu"
              className="absolute inset-0 bg-slate-950/50"
              onClick={() => setMenuOpen(false)}
            />
            <aside id="mobile-navigation" className="relative flex h-full w-72 max-w-[85vw] flex-col bg-primary-900 text-white shadow-xl">
              {navContent}
            </aside>
          </div>
        )}

        <main className="min-h-[calc(100vh-4rem)] min-w-0">
          <div className="mx-auto w-full max-w-[1600px] p-4 sm:p-6 lg:p-8">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
