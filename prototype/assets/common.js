/* 公共导航渲染（原生 JS，无框架） */
(function () {
  const pages = [
    { key: 'home', href: 'index.html', label: '总览' },
    { key: 'track', href: 'track.html', label: '运单追踪' },
    { key: 'branch', href: 'branch.html', label: '网点监控' },
    { key: 'dashboard', href: 'dashboard.html', label: '时效看板' }
  ];
  function render() {
    const host = document.getElementById('topbar');
    if (!host) return;
    const active = document.body.dataset.page || 'home';
    host.className = 'topbar';
    host.innerHTML =
      '<div class="logo"><span class="logo-mark">智</span><span>智运快递 · HBase 轨迹平台</span></div>' +
      '<nav class="nav">' + pages.map(p =>
        '<a href="' + p.href + '" class="' + (p.key === active ? 'active' : '') + '">' + p.label + '</a>'
      ).join('') + '</nav>' +
      '<div class="env"><span class="dot"></span> HBase 16 Regions · medium/seed=42</div>';
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', render);
  else render();
})();
