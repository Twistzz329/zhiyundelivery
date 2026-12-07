"""happybase 连接工具。"""
import happybase
from config import HBASE_HOST, HBASE_PORT, HBASE_COMPAT, HBASE_TIMEOUT


def connect():
    return happybase.Connection(
        HBASE_HOST,
        port=HBASE_PORT,
        compat=HBASE_COMPAT,
        timeout=HBASE_TIMEOUT,
        table_prefix=None,
    )


def health():
    conn = connect()
    try:
        conn.open()
        tables = [t.decode() if isinstance(t, bytes) else t for t in conn.tables()]
        return {'ok': True, 'tables': tables}
    finally:
        conn.close()
