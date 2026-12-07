"""离线时效分析：扫描轨迹表，计算签收率与网点妥投时长，写回 stats 表。

口径：按运单首次揽收日期归属；签收事件可发生在该日之后（全表扫描后关联）。
"""
import argparse
import datetime
import time

import happybase

from config import HBASE_HOST, HBASE_PORT, HBASE_COMPAT, HBASE_TIMEOUT, TABLE_TRACE, TABLE_STATS

TZ8 = datetime.timezone(datetime.timedelta(hours=8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', default='20260116')
    args = ap.parse_args()

    conn = happybase.Connection(HBASE_HOST, port=HBASE_PORT,
                                compat=HBASE_COMPAT, timeout=HBASE_TIMEOUT)
    conn.open()
    first = {}
    signed = {}
    t0 = time.time()
    for _, v in conn.table(TABLE_TRACE).scan(
            columns=['e:ts', 'e:event', 'e:branch', 'e:waybill']):
        d = {k.decode() if isinstance(k, bytes) else k:
             (val.decode() if isinstance(val, bytes) else val) for k, val in v.items()}
        ts = int(d.get('e:ts', 0))
        no = d.get('e:waybill')
        ev = d.get('e:event')
        if ev == '揽收':
            if no not in first or ts < first[no][0]:
                first[no] = (ts, d.get('e:branch'))
        elif ev == '签收':
            if no not in signed or ts > signed[no]:
                signed[no] = ts
    print(f'scan done {time.time()-t0:.1f}s, waybills={len(first)}, signed={len(signed)}')

    picked = {no: v for no, v in first.items()
              if datetime.datetime.fromtimestamp(v[0], TZ8).strftime('%Y%m%d') == args.date}
    stat = conn.table(TABLE_STATS)
    prefix = f'{args.date}_'
    stale = [k for k, _ in stat.scan(row_start=prefix, row_stop=prefix + '~')]
    for k in stale:
        stat.delete(k)
    print(f'deleted {len(stale)} stale stats rows')

    branch_total, branch_signed, branch_hours = {}, {}, {}
    global_hours = []
    for no, (ts, branch) in picked.items():
        branch_total[branch] = branch_total.get(branch, 0) + 1
        if no in signed and signed[no] >= ts:
            hours = (signed[no] - ts) / 3600
            branch_signed[branch] = branch_signed.get(branch, 0) + 1
            branch_hours.setdefault(branch, []).append(hours)
            global_hours.append(hours)
    for branch, total in branch_total.items():
        s = branch_signed.get(branch, 0)
        hs = branch_hours.get(branch, [])
        stat.put(f'{args.date}_{branch}', {
            'stat:date': args.date,
            'stat:branch': branch,
            'stat:total': str(total),
            'stat:signed': str(s),
            'stat:sign_rate': f'{100*s/total:.2f}',
            'stat:avg_delivery_h': f'{sum(hs)/len(hs):.2f}' if hs else '0',
        })
    print(f'wrote {len(branch_total)} rows to {TABLE_STATS}, '
          f'picked={len(picked)}, signed={len(global_hours)}, '
          f'global rate={100*len(global_hours)/max(len(picked),1):.2f}%, '
          f'avg={sum(global_hours)/max(len(global_hours),1):.2f}h')
    conn.close()


if __name__ == '__main__':
    main()
