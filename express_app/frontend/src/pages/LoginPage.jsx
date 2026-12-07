import React, { useEffect, useState } from 'react'
import { api } from '../api'

export default function LoginPage({ onLogin }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [captcha, setCaptcha] = useState('')
  const [captchaData, setCaptchaData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function refreshCaptcha() {
    setError('')
    try {
      const data = await api.auth.captcha()
      setCaptchaData(data)
      setCaptcha('')
    } catch (e) {
      setError('验证码加载失败，请点击图片重试')
      setCaptchaData(null)
    }
  }

  useEffect(() => { refreshCaptcha() }, [])

  async function submit(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const user = await api.auth.login({
        username, password,
        captchaId: captchaData?.captchaId,
        captcha,
      })
      onLogin(user)
    } catch (err) {
      setError(err.message)
      await refreshCaptcha()
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-bg">
        <div className="login-card">
          <div className="login-brand">
            <span className="mark">智</span>
            <div>
              <h1>智运快递 · HBase 轨迹平台</h1>
              <p>登录以访问运单追踪、网点监控与时效看板</p>
            </div>
          </div>

          <div className="login-hint">
            <strong>演示账号（点击自动填入）</strong>
            <button type="button" onClick={() => { setUsername('admin'); setPassword('admin123') }}>
              admin / admin123（管理员）
            </button>
            <button type="button" onClick={() => { setUsername('viewer'); setPassword('viewer123') }}>
              viewer / viewer123（演示用户）
            </button>
          </div>

          <form onSubmit={submit}>
            <label className="field">
              <span>用户名</span>
              <input value={username} onChange={e => setUsername(e.target.value)}
                placeholder="请输入用户名" autoComplete="username" required />
            </label>
            <label className="field">
              <span>密码</span>
              <input type="password" value={password} onChange={e => setPassword(e.target.value)}
                placeholder="请输入密码" autoComplete="current-password" required />
            </label>
            <label className="field">
              <span>人机验证</span>
              <div className="captcha-row">
                <input value={captcha} onChange={e => setCaptcha(e.target.value)}
                  placeholder="请输入右侧字符" maxLength={4} required
                  style={{ textTransform: 'uppercase' }} />
                <button type="button" className="captcha-box" onClick={refreshCaptcha}
                  title="点击更换验证码" aria-label="点击更换验证码">
                  {captchaData?.svg
                    ? <img src={`data:image/svg+xml;charset=utf-8,${encodeURIComponent(captchaData.svg)}`} alt="验证码" />
                    : <span>加载中…</span>}
                </button>
              </div>
            </label>

            {error && <div className="login-error">{error}</div>}
            <button className="primary login-btn" type="submit" disabled={loading}>
              {loading ? '登录中…' : '安全登录'}
            </button>
          </form>

          <div className="login-footnote small muted">验证码不区分大小写，点击图片可更换</div>
        </div>
      </div>
    </div>
  )
}
