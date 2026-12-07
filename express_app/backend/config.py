"""项目配置：HBase 连接与数据表命名。"""
import os

HBASE_HOST = os.getenv('HBASE_HOST', '192.168.88.101')
HBASE_PORT = int(os.getenv('HBASE_PORT', '9090'))
HBASE_COMPAT = os.getenv('HBASE_COMPAT', '0.98')
HBASE_TIMEOUT = int(os.getenv('HBASE_TIMEOUT', '30000'))

NAMESPACE = 'express'
TABLE_WAYBILL = f'{NAMESPACE}:waybill'
TABLE_TRACE = f'{NAMESPACE}:trace'
TABLE_BRANCH_IDX = f'{NAMESPACE}:branch_idx'
TABLE_EXCEPTION = f'{NAMESPACE}:exception'
TABLE_STATS = f'{NAMESPACE}:stats'

ALL_TABLES = [TABLE_WAYBILL, TABLE_TRACE, TABLE_BRANCH_IDX, TABLE_EXCEPTION, TABLE_STATS]

DATA_DIR = os.getenv(
    'EXPRESS_DATA_DIR',
    r'C:\Users\PC\Downloads\express_tracking\data'
)

LEGAL_EVENTS = {'揽收', '入库', '转运', '出库', '派送', '签收', '异常', '滞留'}
SALTS = '0123456789abcdef'
