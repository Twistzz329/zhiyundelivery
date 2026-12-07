"""清洗并导入真实 TSV 到 HBase（轨迹表 + 网点索引表双写）。

用法：
  python import_data.py --limit 20000          # 小规模试导
  python import_data.py --dual --batch-size 1000
"""
import argparse
import datetime
import pathlib
import time

import happybase

from config import (
    DATA_DIR, TABLE_WAYBILL, TABLE_TRACE, TABLE_BRANCH_IDX, TABLE_EXCEPTION,
    LEGAL_EVENTS, HBASE_HOST, HBASE_PORT, HBASE_COMPAT, HBASE_TIMEOUT,
)


def rows(name):
    with (pathlib.Path(DATA_DIR) / name).open('r', encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.rstrip('\n')
            if line:
                yield line.split('\t')


def load_branches():
    return {r[0] for r in rows('branch.tsv')}


def clean_trace(legal_branches, limit=None):
    """产出 (rowkey, waybill, ts, event, branch, city, operator, device, reason, eid, rt, seq, date)。"""
    count = 0
    for r in rows('trace.tsv'):
        if len(r) < 10:
            continue
        rk, no, ts, event, bid, city, op, dev, reason, eid = r[:10]
        if event not in LEGAL_EVENTS or bid not in legal_branches:
            continue
        ts_i = int(ts)
        rt = 9999999999 - ts_i
        seq = rk.rsplit('_', 1)[-1]
        date = datetime.datetime.fromtimestamp(ts_i).strftime('%Y%m%d')
        yield (rk, no, ts_i, event, bid, city, op, dev, reason, eid, rt, seq, date)
        count += 1
        if limit and count >= limit:
            return


def build_trace_columns(r):
    rk, no, ts, event, bid, city, op, dev, reason, eid, rt, seq, date = r
    data = {
        'e:waybill': no,
        'e:ts': str(ts),
        'e:event': event,
        'e:branch': bid,
        'e:city': city,
        'e:event_id': eid,
        'e:seq': seq,
        'e:reverse_ts': str(rt),
    }
    if op:
        data['e:operator'] = op
    if dev:
        data['e:device'] = dev
    if reason:
        data['e:reason'] = reason
    return data


def build_branch_idx_row(r):
    rk, no, ts, event, bid, city, op, dev, reason, eid, rt, seq, date = r
    salt = rk[0]
    return f'{salt}_{bid}_{date}_{rt}_{no}_{seq}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dual', action='store_true', help='双写 branch_idx')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--batch-size', type=int, default=1000)
    ap.add_argument('--skip-trace', action='store_true')
    ap.add_argument('--skip-waybill', action='store_true')
    ap.add_argument('--skip-exception', action='store_true')
    args = ap.parse_args()

    conn = happybase.Connection(HBASE_HOST, port=HBASE_PORT, compat=HBASE_COMPAT,
                                timeout=HBASE_TIMEOUT)
    conn.open()
    legal = load_branches()
    t0 = time.time()

    status_ts = {}

    if not args.skip_trace:
        trace = conn.table(TABLE_TRACE)
        idx = conn.table(TABLE_BRANCH_IDX) if args.dual else None
        n = 0
        with trace.batch(batch_size=args.batch_size, transaction=False) as bt:
            bic = idx.batch(batch_size=args.batch_size, transaction=False) if idx else None
            for r in clean_trace(legal, args.limit or None):
                bt.put(r[0], build_trace_columns(r))
                if bic:
                    bic.put(build_branch_idx_row(r), build_trace_columns(r))
                event = r[3]
                no = r[1]
                stage_map = {'揽收': '已揽收', '转运': '运输中', '出库': '运输中',
                             '派送': '派送中', '签收': '已签收'}
                stage = stage_map.get(event)
                if stage:
                    status_ts.setdefault(no, {})[stage] = r[2]
                n += 1
                if n % 200000 == 0:
                    print(f'trace {n:,}', flush=True)
            if bic:
                bic.__exit__(None, None, None)
        print(f'trace imported {n:,} rows, {time.time()-t0:.1f}s', flush=True)

    if not args.skip_waybill:
        wb = conn.table(TABLE_WAYBILL)
        n = 0
        with wb.batch(batch_size=args.batch_size, transaction=False) as b:
            for r in rows('waybill.tsv'):
                if args.limit and n >= args.limit:
                    break
                if len(r) < 10:
                    continue
                no, _, sender, src, dst, sb, db, cts, status, weight = r[:10]
                data = {
                    'base:sender': sender,
                    'base:src_city': src,
                    'base:dst_city': dst,
                    'base:src_branch': sb,
                    'base:dst_branch': db,
                    'base:weight_g': weight,
                    'base:create_ts': cts,
                }
                stages = status_ts.get(no, {})
                if stages:
                    for stage, ts in stages.items():
                        wb.put(no, {'status:value': stage}, timestamp=ts * 1000)
                else:
                    wb.put(no, {'status:value': status}, timestamp=int(cts) * 1000)
                b.put(no, data)
                n += 1
        print(f'waybill imported {n:,} rows, {time.time()-t0:.1f}s', flush=True)

    if not args.skip_exception:
        ex = conn.table(TABLE_EXCEPTION)
        n = 0
        with ex.batch(batch_size=args.batch_size, transaction=False) as b:
            for r in rows('exception.tsv'):
                if args.limit and n >= args.limit:
                    break
                if len(r) < 6:
                    continue
                rk, date, bid, no, event, reason = r[:6]
                b.put(rk, {
                    'e:date': date, 'e:branch': bid, 'e:waybill': no,
                    'e:event': event, 'e:reason': reason,
                })
                n += 1
        print(f'exception imported {n:,} rows, {time.time()-t0:.1f}s', flush=True)

    conn.close()
    print('DONE', round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    main()
