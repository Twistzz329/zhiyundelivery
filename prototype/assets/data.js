/* 原型数据：全部取自真实下发的 TSV（medium / seed=42），字段结构与 REST 返回一致 */
window.MOCK = {
  health: { code: 0, message: 'ok', data: { hbase: 'connected', regions: 16, dataset: 'medium/seed=42' } },

  waybill: {
    no: 'WB0000000001', sender: '水浩然', phone: '138****0001',
    srcCity: '无锡', dstCity: '沈阳', srcBranch: 'B0104', dstBranch: 'B0004',
    weightG: 17192, createTs: '2026-05-29 00:03:39',
    status: '已签收', signed: true
  },

  traces: [
    { rowkey: '1_WB0000000001_8219910518_09', ts: '2026-05-30 05:18:01', rt: 8219910518, seq: '09', event: '转运', branch: 'B0001', city: '福州', operator: '', device: '', reason: '' },
    { rowkey: '1_WB0000000001_8219931608_08', ts: '2026-05-29 23:26:31', rt: 8219931608, seq: '08', event: '转运', branch: 'B0005', city: '西安', operator: '', device: '', reason: '' },
    { rowkey: '1_WB0000000001_8219949948_07', ts: '2026-05-29 18:20:51', rt: 8219949948, seq: '07', event: '转运', branch: 'B0237', city: '福州', operator: '', device: '', reason: '' },
    { rowkey: '1_WB0000000001_8219963433_06', ts: '2026-05-29 14:36:06', rt: 8219963433, seq: '06', event: '揽收', branch: 'B0005', city: '西安', operator: '戚磊', device: '手持终端-B', reason: '' },
    { rowkey: '1_WB0000000001_8219971010_05', ts: '2026-05-29 12:29:49', rt: 8219971010, seq: '05', event: '签收', branch: 'B0004', city: '沈阳', operator: '韩思远', device: '手持终端-B', reason: '' },
    { rowkey: '1_WB0000000001_8219975220_04', ts: '2026-05-29 11:19:39', rt: 8219975220, seq: '04', event: '派送', branch: 'B0004', city: '沈阳', operator: '华伟', device: 'PDA-02', reason: '' },
    { rowkey: '1_WB0000000001_8219978503_03', ts: '2026-05-29 10:24:56', rt: 8219978503, seq: '03', event: '出库', branch: 'B0407', city: '郑州', operator: '', device: '', reason: '' },
    { rowkey: '1_WB0000000001_8219981630_02', ts: '2026-05-29 09:32:49', rt: 8219981630, seq: '02', event: '转运', branch: 'B0409', city: '西安', operator: '', device: '', reason: '' },
    { rowkey: '1_WB0000000001_8219992604_01', ts: '2026-05-29 06:29:55', rt: 8219992604, seq: '01', event: '入库', branch: 'B0104', city: '无锡', operator: '', device: '', reason: '' },
    { rowkey: '1_WB0000000001_8220013797_00', ts: '2026-05-29 00:36:42', rt: 8220013797, seq: '00', event: '揽收', branch: 'B0104', city: '无锡', operator: '袁艳', device: 'PDA-02', reason: '' }
  ],

  statusHistory: [
    { value: '已签收', ts: '2026-05-29 12:29:49', version: 3 },
    { value: '派送中', ts: '2026-05-29 11:19:39', version: 2 },
    { value: '运输中', ts: '2026-05-29 09:32:49', version: 1 },
    { value: '已揽收', ts: '2026-05-29 00:36:42', version: 0 }
  ],

  branchDay: {
    branch: 'B0449', date: '20260116', total: 472, elapsedMs: 148,
    rows: [
      { rowkey: '1_WB0000052513_8231428650_08', waybill: 'WB0000052513', ts: '21:49:09', event: '揽收', city: '青岛', operator: '', device: '' },
      { rowkey: '4_WB0000086052_8231454698_02', waybill: 'WB0000086052', ts: '14:35:01', event: '转运', city: '青岛', operator: '', device: '' },
      { rowkey: '4_WB0000095412_8231467715_08', waybill: 'WB0000095412', ts: '10:58:04', event: '入库', city: '青岛', operator: '', device: '' },
      { rowkey: '9_WB0000104681_8231488523_07', waybill: 'WB0000104681', ts: '05:11:16', event: '入库', city: '青岛', operator: '', device: '' },
      { rowkey: '9_WB0000132889_8231494183_01', waybill: 'WB0000132889', ts: '03:36:56', event: '入库', city: '青岛', operator: '', device: '' },
      { rowkey: '0_WB0000170016_8231436960_07', waybill: 'WB0000170016', ts: '19:30:39', event: '入库', city: '青岛', operator: '', device: '' },
      { rowkey: '4_WB0000176676_8231455395_02', waybill: 'WB0000176676', ts: '14:23:24', event: '转运', city: '青岛', operator: '', device: '' },
      { rowkey: '4_WB0000185556_8231453711_09', waybill: 'WB0000185556', ts: '14:51:28', event: '揽收', city: '青岛', operator: '', device: '' }
    ]
  },

  exceptions: [
    { id: 'EV0000000055', date: '20260116', branch: 'B0097', waybill: 'WB0000000006', event: '异常', reason: '地址不详' },
    { id: 'EV0000007625', date: '20260116', branch: 'B0003', waybill: 'WB0000000760', event: '滞留', reason: '天气延误' },
    { id: 'EV0000022189', date: '20260116', branch: 'B0005', waybill: 'WB0000002225', event: '异常', reason: '中转积压' },
    { id: 'EV0000025551', date: '20260116', branch: 'B0171', waybill: 'WB0000002561', event: '异常', reason: '收件人拒收' }
  ],

  stats: {
    global: { date: '20260116', signRate: 99.91, avgDeliveryH: 19.85, total: 1093, signed: 1092 },
    branches: [
      { code: 'B0005', name: '西安', total: 17892, signed: 16721, signRate: 93.46, avgH: 18.22 },
      { code: 'B0004', name: '沈阳', total: 17785, signed: 16673, signRate: 93.75, avgH: 20.86 },
      { code: 'B0002', name: '深圳', total: 17732, signed: 16444, signRate: 92.74, avgH: 20.32 },
      { code: 'B0001', name: '福州', total: 17660, signed: 16828, signRate: 95.29, avgH: 19.56 },
      { code: 'B0003', name: '北京', total: 17638, signed: 16916, signRate: 95.91, avgH: 19.21 }
    ],
    trend: [
      { date: '01-10', rate: 100.00 }, { date: '01-11', rate: 99.91 },
      { date: '01-12', rate: 99.82 }, { date: '01-13', rate: 99.91 },
      { date: '01-14', rate: 99.81 }, { date: '01-15', rate: 99.91 },
      { date: '01-16', rate: 99.91 }
    ]
  }
};
