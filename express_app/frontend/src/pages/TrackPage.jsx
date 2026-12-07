import React, { useState } from 'react'
import { api } from '../api'

export default function TrackPage() {
  const [no, setNo] = useState('WB0000000001')
  const [wb, setWb] = useState(null)
  const [traces, setTraces] = useState([])
  const [statuses, setStatuses] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function search(e) {
    e?.preventDefault()
    setError(''); setLoading(true); setWb(null); setTraces([]); setStatuses([])
    try {
      const [w, t, s] = await Promise.all([
        api.waybill(no), api.trace(no), api.status(no),
      ])
      setWb(w); setTraces(t); setStatuses(s)
    } catch (err) {
      setError(err.message)
    } finally { setLoading(false) }
  }

  return (
    <div>
      <div className="page-head">
        <div><h1>运单追踪</h1><p>get 详情 + 盐前缀 scan 轨迹 + cells 多版本状态</p></div>
        <span className="badge blue">Q1 / Q2 / Q8</span>
      </div>
      <form className="card" style={{ marginBottom: 16 }} onSubmit={search}>
        <div className="searchbar">
          <input value={no} onChange={e => setNo(e.target.value)} placeholder="运单号" />
          <button className="primary" type="submit">查询</button>
          <span className="muted small">示例：WB0000000001</span>
        </div>
      </form>
      {error && <div className="card" style={{ color: '#dc2626' }}>{error}</div>}
      {loading && <div className="card">加载中…</div>}
      {wb && (
        <div className="grid cols-2">
          <div>
            <div className="card" style={{ marginBottom: 16 }}>
              <h2>运单详情</h2>
              <div className="kv">
                <div><div className="k">运单号</div><div className="v">{no}</div></div>
                <div><div className="k">寄件人</div><div className="v">{wb['base:sender']}</div></div>
                <div><div className="k">当前状态</div><div className="v"><span className="badge ok">{wb['status:value']}</span></div></div>
                <div><div className="k">始发</div><div className="v">{wb['base:src_city']} · {wb['base:src_branch']}</div></div>
                <div><div className="k">目的</div><div className="v">{wb['base:dst_city']} · {wb['base:dst_branch']}</div></div>
                <div><div className="k">重量 / 创建</div><div className="v">{wb['base:weight_g']} g · {wb['base:create_ts']}</div></div>
              </div>
            </div>
            <div className="card">
              <h2>状态变更历史 <span className="muted small">VERSIONS=3</span></h2>
              <table><thead><tr><th>版本</th><th>状态</th></tr></thead><tbody>
                {statuses.map((s, i) => <tr key={i}><td>v{statuses.length - i}</td><td><span className="badge blue">{s}</span></td></tr>)}
              </tbody></table>
            </div>
          </div>
          <div className="card">
            <h2>全程轨迹 <span className="muted small">{traces.length} 条 · 时间倒序</span></h2>
            <div className="timeline">
              {traces.map((t, i) => (
                <div className={'tl ' + (i === 0 ? 'first' : '')} key={t['e:seq'] || t.rowkey}>
                  <div className="tl-head"><strong>{t['e:event']}</strong>
                    <span className="badge blue">{t['e:branch']}</span>
                    <span className="tl-time">{new Date(Number(t['e:ts']) * 1000).toLocaleString('zh-CN')}</span>
                  </div>
                  <div className="tl-meta">
                    {t['e:city']}{t['e:operator'] ? ` · ${t['e:operator']} / ${t['e:device']}` : ' · 稀疏列未写操作员/设备'}
                    {t['e:reason'] ? ` · ${t['e:reason']}` : ''}
                    <br /><code>{t.rowkey}</code>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
      <div className="footer">数据来源：express:waybill / express:trace · HBase 192.168.88.101</div>
    </div>
  )
}
