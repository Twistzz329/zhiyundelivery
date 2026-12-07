"""Flask REST 服务：把 T6 的 8 类查询封装为接口，供 React 前端调用。"""
import datetime
import os

from flask import Flask, g, jsonify, request
import happybase

import auth

from config import (
    HBASE_HOST, HBASE_PORT, HBASE_COMPAT, HBASE_TIMEOUT,
    TABLE_WAYBILL, TABLE_TRACE, TABLE_BRANCH_IDX, TABLE_EXCEPTION, TABLE_STATS,
    SALTS,
)

app = Flask(__name__)


def conn():
    """每个请求使用独立 HBase 连接：happybase 的 Thrift 连接不是线程安全的。

    前端查询页会并发请求 waybill / trace / status，若共用单一连接，
    并发 scan 会互相干扰，HBase Thrift 会返回 "Missing result"。
    """
    if 'hbase_conn' not in g:
        c = happybase.Connection(HBASE_HOST, port=HBASE_PORT,
                                 compat=HBASE_COMPAT, timeout=HBASE_TIMEOUT)
        c.open()
        g.hbase_conn = c
    return g.hbase_conn


@app.teardown_appcontext
def close_conn(exc=None):
    c = g.pop('hbase_conn', None)
    if c is not None:
        try:
            c.close()
        except Exception:
            pass


@app.after_request
def cors(resp):
    resp.headers['Access-Control-Allow-Origin'] = '*'
    resp.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    resp.headers['Access-Control-Allow-Methods'] = 'GET,POST,OPTIONS'
    return resp


def dec(v):
    if isinstance(v, bytes):
        return v.decode('utf-8', errors='replace')
    return v


def row_dict(row):
    return {dec(k): dec(v) for k, v in row.items()}


def ok(data):
    return jsonify({'code': 0, 'message': 'ok', 'data': data})


def fail(msg, code=400):
    return jsonify({'code': code, 'message': msg, 'data': None}), code


@app.errorhandler(Exception)
def on_error(e):
    # 保留 HTTPException 的原始状态码（如 404/405），避免前端误判为后端故障
    try:
        from werkzeug.exceptions import HTTPException
        if isinstance(e, HTTPException):
            return fail(e.description or str(e), e.code or 400)
    except Exception:
        pass
    return fail(str(e), 503)


@app.route('/api/health')
def health():
    try:
        c = conn()
        tables = [dec(t) for t in c.tables()]
        return ok({'hbase': 'connected', 'host': HBASE_HOST,
                   'tables': tables, 'dataset': 'medium/seed=42'})
    except Exception as e:
        return fail(str(e), 503)


@app.route('/api/waybill/<no>')
def waybill(no):
    row = conn().table(TABLE_WAYBILL).row(no)
    if not row:
        return fail('waybill not found', 404)
    return ok(row_dict(row))


@app.route('/api/trace/<no>')
def trace(no):
    salt = f'{int(no[2:]) % 16:x}'
    rows = conn().table(TABLE_TRACE).scan(
        row_start=f'{salt}_{no}_', row_stop=f'{salt}_{no}_~')
    return ok([{'rowkey': dec(k), **row_dict(v)} for k, v in rows])


@app.route('/api/trace/<no>/range')
def trace_range(no):
    start = request.args.get('start')
    end = request.args.get('end')
    if not start or not end:
        return fail('start and end are required, format YYYY-MM-DD HH:MM:SS')
    try:
        ts_start = int(datetime.datetime.strptime(start, '%Y-%m-%d %H:%M:%S')
                       .replace(tzinfo=datetime.timezone(datetime.timedelta(hours=8))).timestamp())
        ts_end = int(datetime.datetime.strptime(end, '%Y-%m-%d %H:%M:%S')
                     .replace(tzinfo=datetime.timezone(datetime.timedelta(hours=8))).timestamp())
    except ValueError:
        return fail('invalid datetime format')
    salt = f'{int(no[2:]) % 16:x}'
    rt_hi = 9999999999 - ts_start
    rt_lo = 9999999999 - ts_end
    rows = conn().table(TABLE_TRACE).scan(
        row_start=f'{salt}_{no}_{rt_lo}_', row_stop=f'{salt}_{no}_{rt_hi}_~')
    return ok([{'rowkey': dec(k), **row_dict(v)} for k, v in rows])


@app.route('/api/branch/<bid>/traces')
def branch_traces(bid):
    date = request.args.get('date')
    limit = int(request.args.get('limit', '500'))
    if not date:
        return fail('date is required, format YYYYMMDD')
    table = conn().table(TABLE_BRANCH_IDX)
    all_rows = []
    for salt in SALTS:
        prefix = f'{salt}_{bid}_{date}_'
        for k, v in table.scan(row_start=prefix, row_stop=prefix + '~'):
            all_rows.append((dec(k), row_dict(v)))
    all_rows.sort(key=lambda x: x[0], reverse=True)
    return ok([{'rowkey': k, **v} for k, v in all_rows[:limit]])


@app.route('/api/traces/filter')
def traces_filter():
    date = request.args.get('date')
    event = request.args.get('event')
    branch = request.args.get('branch')
    limit = int(request.args.get('limit', '200'))
    if not date:
        return fail('date is required for filtered scan')
    table = conn().table(TABLE_BRANCH_IDX)
    out = []
    if branch:
        for salt in SALTS:
            prefix = f'{salt}_{branch}_{date}_'
            for k, v in table.scan(row_start=prefix, row_stop=prefix + '~'):
                d = row_dict(v)
                if event and d.get('e:event') != event:
                    continue
                out.append({'rowkey': dec(k), **d})
                if len(out) >= limit:
                    break
            if len(out) >= limit:
                break
    else:
        for k, v in table.scan(columns=['e:event', 'e:branch', 'e:waybill', 'e:ts']):
            d = row_dict(v)
            if event and d.get('e:event') != event:
                continue
            out.append({'rowkey': dec(k), **d})
            if len(out) >= limit:
                break
    return ok(out)


@app.route('/api/exceptions')
def exceptions():
    date = request.args.get('date')
    branch = request.args.get('branch')
    if not date:
        return fail('date is required')
    prefix = f'{date}_' + (branch + '_' if branch else '')
    rows = conn().table(TABLE_EXCEPTION).scan(row_start=prefix, row_stop=prefix + '~')
    return ok([{'rowkey': dec(k), **row_dict(v)} for k, v in rows])


@app.route('/api/traces')
def traces_page():
    branch = request.args.get('branch')
    date = request.args.get('date')
    cursor = request.args.get('row_start')
    limit = int(request.args.get('limit', '20'))
    if not branch or not date:
        return fail('branch and date are required')
    table = conn().table(TABLE_BRANCH_IDX)
    out = []
    for salt in SALTS:
        prefix = f'{salt}_{branch}_{date}_'
        start = cursor if cursor and cursor.startswith(prefix) else prefix
        for k, v in table.scan(row_start=start, row_stop=prefix + '~', limit=limit + 1):
            out.append({'rowkey': dec(k), **row_dict(v)})
            if len(out) >= limit + 1:
                break
        if len(out) >= limit + 1:
            break
    has_more = len(out) > limit
    page = out[:limit]
    return ok({'rows': page, 'next_cursor': page[-1]['rowkey'] if has_more and page else None,
               'has_more': has_more})


@app.route('/api/waybill/<no>/status')
def status_history(no):
    cells = conn().table(TABLE_WAYBILL).cells(no, 'status:value', versions=3)
    values = [dec(c) for c in cells]
    order = {'已揽收': 0, '运输中': 1, '派送中': 2, '已签收': 3, '异常': 4}
    values.sort(key=lambda v: order.get(v, 9))
    return ok(values[-3:][::-1])


@app.route('/api/stats')
def stats():
    date = request.args.get('date', '20260116')
    prefix = f'{date}_'
    rows = conn().table(TABLE_STATS).scan(row_start=prefix, row_stop=prefix + '~')
    return ok([{'rowkey': dec(k), **row_dict(v)} for k, v in rows])


auth.init_app(app, conn)

if __name__ == '__main__':
    auth.ensure_users()
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '5000')), debug=False, threaded=True)
