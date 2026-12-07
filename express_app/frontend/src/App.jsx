import React, { useEffect, useState } from 'react'
import { api } from './api'
import LoginPage from './pages/LoginPage'
import TrackPage from './pages/TrackPage'
import BranchPage from './pages/BranchPage'
import DashboardPage from './pages/DashboardPage'

const PAGES = [
  { key: 'track', label: '运单追踪' },
  { key: 'branch', label: '网点监控' },
  { key: 'dashboard', label: '时效看板' },
]

export default function App() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(true)
  const [page, setPage] = useState('track')
  const [health, setHealth] = useState(null)

  useEffect(() => {
    api.auth.me().then(setUser).catch(() => setUser(null))
      .finally(() => setChecking(false))
  }, [])

  useEffect(() => {
    if (!user) return
    api.health().then(setHealth).catch(() => setHealth({ hbase: 'disconnected' }))
  }, [user])

  async function logout() {
    await api.auth.logout().catch(() => {})
    setUser(null)
    setHealth(null)
  }

  if (checking) return <div className="boot">正在验证登录状态…</div>
  if (!user) return <LoginPage onLogin={setUser} />

  return (
    <div>
      <header className="topbar">
        <div className="logo"><span className="mark">智</span> 智运快递 · HBase 轨迹平台</div>
        <nav>
          {PAGES.map(p => (
            <button key={p.key} className={page === p.key ? 'active' : ''}
              onClick={() => setPage(p.key)}>{p.label}</button>
          ))}
        </nav>
        <div className="env">
          <span className={'dot ' + (health?.hbase === 'connected' ? '' : 'off')} />
          {health?.hbase === 'connected' ? `HBase ${health.host} · 16 Regions` : 'HBase 连接中/离线'}
        </div>
        <div className="userbox">
          <span className="user-badge">{user.display || user.username}</span>
          <button className="logout-btn" onClick={logout}>退出</button>
        </div>
      </header>
      <main className="wrap">
        {page === 'track' && <TrackPage />}
        {page === 'branch' && <BranchPage />}
        {page === 'dashboard' && <DashboardPage />}
      </main>
    </div>
  )
}
