async function get(path, options = {}) {
  const res = await fetch(path, { credentials: 'same-origin', ...options })
  const json = await res.json()
  if (json.code !== 0) {
    const err = new Error(json.message || '请求失败')
    err.status = res.status
    throw err
  }
  return json.data
}

function post(path, body) {
  return get(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body || {}),
  })
}

export const api = {
  health: () => get('/api/health'),
  waybill: (no) => get(`/api/waybill/${no}`),
  trace: (no) => get(`/api/trace/${no}`),
  traceRange: (no, start, end) =>
    get(`/api/trace/${no}/range?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`),
  branchTraces: (bid, date, limit = 200) =>
    get(`/api/branch/${bid}/traces?date=${date}&limit=${limit}`),
  tracesPage: (bid, date, rowStart, limit = 20) =>
    get(`/api/traces?branch=${bid}&date=${date}&limit=${limit}${rowStart ? `&row_start=${encodeURIComponent(rowStart)}` : ''}`),
  exceptions: (date, branch) =>
    get(`/api/exceptions?date=${date}${branch ? `&branch=${branch}` : ''}`),
  status: (no) => get(`/api/waybill/${no}/status`),
  stats: (date) => get(`/api/stats?date=${date}`),

  auth: {
    me: () => get('/api/auth/me'),
    captcha: () => get('/api/auth/captcha'),
    login: (payload) => post('/api/auth/login', payload),
    logout: () => post('/api/auth/logout'),
  },
}
