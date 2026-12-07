import React, { useState } from 'react'
import { api } from '../api'

export default function BranchPage() {
  const [branch, setBranch] = useState('B0449')
  const [date, setDate] = useState('20260116')
  const [rows, setRows] = useState([])
  const [exceptions, setExceptions] = useState([])
  const [cursor, setCursor] = useState(null)
  const [stack, setStack] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function load(rowStart = null, push = false) {
    setError(''); setLoading(true)
    try {
      const [page, ex] = await Promise.all([
        api.tracesPage(branch, date, rowStart, 20),
        api.exceptions(date),
      ])
      if (push) setStack(s => [...s, rowStart])
      setRows(page.rows)
      setCursor(page.next_cursor)
      setExceptions(ex.filter(e => !branch || e['e:branch'] === branch))
    } catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }

  return (
    <div>
      <div className="page-head">
        <div><h1>网点监控</h1><p>branch_idx 16 桶遍历归并 + 异常表日期前缀 scan</p></div>
        <span className="badge blue">Q4 / Q6 / Q7</span>
      </div>
      <div className="card" style={{ marginBottom: 16 }}>
        <div className="searchbar">
          <select value={branch} onChange={e => setBranch(e.target.value)}>
            <option value="B0449">B0449 青岛城北网点</option>
            <option value="B0002">B0002 深圳总转运中心</option>
            <option value="B0005">B0005 西安总转运中心</option>
            <option value="B0097">B0097 东莞网点</option>
          </select>
          <input value={date} onChange={e => setDate(e.target.value)} placeholder="YYYYMMDD" />
          <button className="primary" onClick={() => { setStack([]); load(null) }}>查询</button>
        </div>
      </div>
      {error && <div className="card" style={{ color: '#dc2626' }}>{error}</div>}
      {loading && <div className="card">加载中…</div>}
      <div className="grid cols-3" style={{ marginBottom: 16 }}>
        <div className="card kpi"><div className="label">当前页明细</div><div className="value">{rows.length}</div></div>
        <div className="card kpi"><div className="label">异常件</div><div className="value">{exceptions.length}</div></div>
        <div className="card kpi"><div className="label">游标</div><div className="value small" style={{ fontSize: 13 }}>{cursor ? '有下一页' : '已到末页'}</div></div>
      </div>
      <div className="grid cols-2">
        <div className="card">
          <h2>作业明细</h2>
          <table><thead><tr><th>运单号</th><th>时间</th><th>事件</th><th>网点</th></tr></thead><tbody>
            {rows.map(r => <tr key={r.rowkey}>
              <td><code>{r['e:waybill']}</code></td>
              <td>{new Date(Number(r['e:ts']) * 1000).toLocaleTimeString('zh-CN')}</td>
              <td>{r['e:event']}</td><td>{r['e:branch']}</td>
            </tr>)}
          </tbody></table>
          <div style={{ display: 'flex', gap: 8, marginTop: 14 }}>
            <button className="ghost" disabled={!stack.length} onClick={() => {
              const prev = stack[stack.length - 1]; setStack(s => s.slice(0, -1)); load(prev)
            }}>上一页</button>
            <button className="ghost" disabled={!cursor} onClick={() => load(cursor, true)}>下一页</button>
          </div>
        </div>
        <div className="card">
          <h2>异常件看板</h2>
          {exceptions.length === 0 && <div className="empty">当日该网点无异常件</div>}
          {exceptions.map(e => <div key={e.rowkey} style={{ border: '1px solid var(--line)', borderRadius: 8, padding: 12, marginBottom: 10 }}>
            <div style={{ display: 'flex', gap: 8 }}><strong>{e['e:waybill']}</strong>
              <span className="badge warn">{e['e:event']}</span></div>
            <div className="muted small" style={{ marginTop: 6 }}>{e['e:branch']} · {e['e:reason']}</div>
          </div>)}
        </div>
      </div>
      <div className="footer">数据来源：express:branch_idx / express:exception</div>
    </div>
  )
}
