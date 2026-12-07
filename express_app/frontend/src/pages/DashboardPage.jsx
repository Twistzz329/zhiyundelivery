import React, { useEffect, useState } from 'react'
import { api } from '../api'

const DATES = ['20260110','20260111','20260112','20260113','20260114','20260115','20260116']

export default function DashboardPage() {
  const [date, setDate] = useState('20260116')
  const [rows, setRows] = useState([])
  const [trend, setTrend] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    setError('')
    Promise.all([
      api.stats(date),
      Promise.all(DATES.map(d => api.stats(d).catch(() => []))),
    ]).then(([r, ts]) => {
      if (!alive) return
      setRows(r)
      setTrend(ts.map((list, i) => {
        const total = list.reduce((s, x) => s + Number(x['stat:signed'] || 0), 0)
        const all = list.reduce((s, x) => s + Number(x['stat:total'] || 0), 0)
        return { date: DATES[i].slice(4), rate: all ? +(100 * total / all).toFixed(2) : 0 }
      }))
    }).catch(e => setError(e.message))
    return () => { alive = false }
  }, [date])

  const total = rows.reduce((s, r) => s + Number(r['stat:total'] || 0), 0)
  const signed = rows.reduce((s, r) => s + Number(r['stat:signed'] || 0), 0)
  const rate = total ? (100 * signed / total).toFixed(2) : '0'
  const hours = rows.map(r => Number(r['stat:avg_delivery_h'] || 0)).filter(Boolean)
  const avg = hours.length ? (hours.reduce((a, b) => a + b, 0) / hours.length).toFixed(2) : '0'
  const maxH = Math.max(24, ...hours)

  return (
    <div>
      <div className="page-head">
        <div><h1>时效看板</h1><p>analytics.py 写回 stats 表 · 原生 SVG 图表</p></div>
        <input value={date} onChange={e => setDate(e.target.value)} placeholder="YYYYMMDD" />
      </div>
      {error && <div className="card" style={{ color: '#dc2626' }}>{error}</div>}
      <div className="grid cols-3" style={{ marginBottom: 16 }}>
        <div className="card kpi"><div className="label">签收率</div><div className="value">{rate}%</div><div className="muted small">signed / total</div></div>
        <div className="card kpi"><div className="label">平均妥投时长</div><div className="value">{avg}<span style={{ fontSize: 14 }}> h</span></div></div>
        <div className="card kpi"><div className="label">当日运单 / 签收</div><div className="value">{total.toLocaleString()}</div><div className="muted small">签收 {signed.toLocaleString()} 单</div></div>
      </div>
      <div className="card" style={{ marginBottom: 16 }}>
        <h2>各网点妥投时长</h2>
        <svg className="chart" viewBox="0 0 520 250" role="img" aria-label="网点妥投时长柱状图">
          <line x1="45" y1="195" x2="505" y2="195" stroke="#e5e7eb" />
          {rows.map((r, i) => {
            const h = Number(r['stat:avg_delivery_h'] || 0) / maxH * 150
            const x = 55 + i * (440 / Math.max(rows.length, 1))
            return <g key={r.rowkey}>
              <rect x={x} y={195 - h} width={Math.min(40, 360 / Math.max(rows.length, 1))} height={h} rx="4" fill="#2563eb" />
              <text x={x + 12} y={190 - h} fontSize="11" fill="#1e3a8a">{r['stat:avg_delivery_h']}</text>
              <text x={x + 12} y="214" fontSize="11" fill="#6b7280">{r['stat:branch']}</text>
            </g>
          })}
        </svg>
      </div>
      <div className="card">
        <h2>签收率趋势 <span className="muted small">近 7 天</span></h2>
        <svg className="chart" viewBox="0 0 520 250" role="img" aria-label="签收率趋势折线图">
          <line x1="45" y1="195" x2="505" y2="195" stroke="#e5e7eb" />
          <polyline fill="none" stroke="#16a34a" strokeWidth="2.5"
            points={trend.map((t, i) => `${55 + i * 75},${195 - (t.rate - 90) / 10 * 150}`).join(' ')} />
          {trend.map((t, i) => <text key={t.date} x={55 + i * 75} y="218" fontSize="11" fill="#6b7280" textAnchor="middle">{t.date}</text>)}
        </svg>
      </div>
      <div className="footer">数据来源：express:stats · HBase 192.168.88.101</div>
    </div>
  )
}
