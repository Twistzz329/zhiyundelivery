"""登录认证 + SVG 图形验证码（人机验证）。

- 用户存放在 express:user，密码使用 pbkdf2_hmac 加盐哈希，不存明文。
- 登录成功后写入 Flask 签名 Session，其余 /api 接口要求已登录。
- 验证码为服务端生成的一次性 SVG，5 分钟过期；连续失败 5 次锁定 60 秒。
"""
import hashlib
import hmac
import os
import random
import re
import secrets
import time

import happybase
from flask import jsonify, request, session

from config import (
    HBASE_HOST, HBASE_PORT, HBASE_COMPAT, HBASE_TIMEOUT,
    NAMESPACE,
)

TABLE_USER = f'{NAMESPACE}:user'
# 生产环境必须设置 FLASK_SECRET_KEY；未设置时每次启动随机生成，避免硬编码密钥泄露
SECRET_KEY = os.getenv('FLASK_SECRET_KEY') or secrets.token_hex(32)
CAPTCHA_TTL = 300
CAPTCHA_CHARS = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
CAPTCHA_COLORS = ['#1d4ed8', '#b91c1c', '#0f766e', '#7c3aed', '#b45309']
PUBLIC_PATHS = {'/api/auth/captcha', '/api/auth/login', '/api/health'}

_captchas = {}
_failures = {}
SEED_USERS = [
    ('admin', 'admin123', 'admin', '系统管理员'),
    ('viewer', 'viewer123', 'viewer', '演示用户'),
]


def init_app(app, conn_func):
    """注册登录相关路由与全局登录校验。"""
    app.secret_key = SECRET_KEY
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        PERMANENT_SESSION_LIFETIME=8 * 3600,
    )

    @app.before_request
    def require_login():
        path = request.path
        if path.startswith('/api/') and path not in PUBLIC_PATHS:
            if not session.get('user'):
                return jsonify({'code': 401, 'message': '请先登录', 'data': None}), 401

    @app.route('/api/auth/captcha')
    def captcha():
        cid, svg = _new_captcha()
        return jsonify({'code': 0, 'message': 'ok',
                        'data': {'captchaId': cid, 'svg': svg}})

    @app.route('/api/auth/login', methods=['POST'])
    def login():
        ip = request.remote_addr or 'unknown'
        wait = _lock_seconds(ip)
        if wait:
            return jsonify({'code': 429, 'message': f'尝试次数过多，请 {wait} 秒后再试',
                            'data': None}), 429
        body = request.get_json(silent=True) or {}
        username = str(body.get('username', '')).strip()
        password = str(body.get('password', ''))
        cid = str(body.get('captchaId', ''))
        answer = str(body.get('captcha', '')).strip()

        if not _check_captcha(cid, answer):
            _record_failure(ip)
            return jsonify({'code': 400, 'message': '验证码错误或已过期',
                            'data': None}), 400

        row = conn_func().table(TABLE_USER).row(username)
        if not row or not _verify_password(
                password, _s(row.get(b'info:salt')), _s(row.get(b'info:password_hash'))):
            _record_failure(ip)
            return jsonify({'code': 401, 'message': '用户名或密码错误',
                            'data': None}), 401

        _failures.pop(ip, None)
        user = {
            'username': username,
            'role': _s(row.get(b'info:role')),
            'display': _s(row.get(b'info:display_name')),
        }
        session.clear()
        session.permanent = True
        session['user'] = user
        return jsonify({'code': 0, 'message': 'ok', 'data': user})

    @app.route('/api/auth/me')
    def me():
        return jsonify({'code': 0, 'message': 'ok', 'data': session.get('user')})

    @app.route('/api/auth/logout', methods=['POST'])
    def logout():
        session.clear()
        return jsonify({'code': 0, 'message': 'ok', 'data': None})


def _s(v):
    if isinstance(v, bytes):
        return v.decode('utf-8', errors='replace')
    return v or ''


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        'sha256', password.encode('utf-8'), bytes.fromhex(salt), 120000).hex()
    return salt, digest


def _verify_password(password, salt, digest):
    if not salt or not digest:
        return False
    try:
        _, calc = hash_password(password, salt)
        return hmac.compare_digest(calc, digest)
    except Exception:
        return False


def ensure_users():
    """建用户表并写入演示账号（幂等）。"""
    conn = happybase.Connection(HBASE_HOST, port=HBASE_PORT,
                                compat=HBASE_COMPAT, timeout=HBASE_TIMEOUT)
    try:
        names = [_s(t) for t in conn.tables()]
        if TABLE_USER not in names:
            conn.create_table(TABLE_USER, {'info': {'max_versions': 1}})
        table = conn.table(TABLE_USER)
        for username, password, role, display in SEED_USERS:
            if table.row(username):
                continue
            salt, digest = hash_password(password)
            table.put(username, {
                'info:password_hash': digest,
                'info:salt': salt,
                'info:role': role,
                'info:display_name': display,
                'info:created': str(int(time.time())),
            })
        print(f'auth ready: {TABLE_USER}, {len(SEED_USERS)} users')
    finally:
        conn.close()


def _new_captcha():
    now = time.time()
    for cid in [k for k, v in _captchas.items() if v['exp'] < now]:
        _captchas.pop(cid, None)
    text = ''.join(random.choice(CAPTCHA_CHARS) for _ in range(4))
    cid = secrets.token_hex(12)
    _captchas[cid] = {'text': text, 'exp': now + CAPTCHA_TTL}
    return cid, _render_svg(text)


def _render_svg(text):
    """生成带旋转字符、干扰线和噪点的一次性验证码 SVG。"""
    w, h = 150, 46
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
             f'viewBox="0 0 {w} {h}">',
             '<rect width="100%" height="100%" fill="#f8fafc"/>']
    for _ in range(2):
        x1, y1 = random.randint(0, w), random.randint(0, h)
        x2, y2 = random.randint(0, w), random.randint(0, h)
        parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                     f'stroke="#dbe3ee" stroke-width="1"/>')
    for i, ch in enumerate(text):
        x, y = 22 + i * 34, 32 + random.randint(-2, 2)
        rot = random.randint(-12, 12)
        color = random.choice(CAPTCHA_COLORS)
        parts.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="26" '
            f'font-family="Georgia,serif" font-weight="bold" '
            f'transform="rotate({rot} {x} {y})">{ch}</text>')
    for _ in range(6):
        cx, cy = random.randint(0, w), random.randint(0, h)
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="1" fill="#dbe3ee"/>')
    parts.append('</svg>')
    return ''.join(parts)


def _check_captcha(cid, answer):
    record = _captchas.pop(cid, None)
    if not record or record['exp'] < time.time():
        return False
    return answer.upper() == record['text']


def _lock_seconds(ip):
    state = _failures.get(ip)
    if not state:
        return 0
    left = int(state['until'] - time.time())
    return max(0, left) if state['count'] >= 5 else 0


def _record_failure(ip):
    now = time.time()
    state = _failures.get(ip)
    if not state or now > state['until']:
        state = {'count': 0, 'until': now + 60}
    state['count'] += 1
    _failures[ip] = state
