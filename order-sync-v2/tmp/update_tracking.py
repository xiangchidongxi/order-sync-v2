#!/usr/bin/env python3
"""更新设备盈利追踪表"""
import json

with open('/root/.openclaw/workspace/skills/order-sync-v2/tmp/orders_result.json') as f:
    data = json.load(f)

store1 = data['store1']
store2 = data['store2']

tracking_records = []

# 一店: 正常订单(overdueDays=0) + 安泓儒例外
for o in store1:
    if o['overdueDays'] == 0:
        tracking_records.append({
            "name": o['name'],
            "imei": ''.join(o['imei'].split()).upper(),
            "daily": round(o['daily'], 2),
            "orderNo": o['orderNo'],
            "model": o['model'],
            "spec": o['spec'],
            "lease": o['lease'],
            "days": o['days'],
            "store": o['store']
        })
    elif o['name'] == '安泓儒' and '5WTZN2Q002Y8L5' in o['imei']:
        # 安泓儒例外: 逾期但日租金正常
        tracking_records.append({
            "name": o['name'],
            "imei": ''.join(o['imei'].split()).upper(),
            "daily": round(o['daily'], 2),
            "orderNo": o['orderNo'],
            "model": o['model'],
            "spec": o['spec'],
            "lease": o['lease'],
            "days": o['days'],
            "store": o['store']
        })

# 二店: 正常订单(overdueDays=0 且 日租金>0)
for o in store2:
    if o['overdueDays'] == 0 and o['daily'] > 0:
        tracking_records.append({
            "name": o['name'],
            "imei": ''.join(o['imei'].split()).upper(),
            "daily": round(o['daily'], 2),
            "orderNo": o['orderNo'],
            "model": o['model'],
            "spec": o['spec'],
            "lease": o['lease'],
            "days": o['days'],
            "store": o['store']
        })

print(f"待写入追踪表: {len(tracking_records)} 条")
for r in tracking_records:
    print(f"  {r['name']} | {r['imei']} | 日租金:{r['daily']} | {r['store']}")

with open('/root/.openclaw/workspace/skills/order-sync-v2/tmp/tracking_update.json', 'w') as f:
    json.dump({"records": tracking_records, "date_col": "14日"}, f, ensure_ascii=False, indent=2)
