#!/usr/bin/env python3
"""处理订单同步到飞书"""

import json

# 加载数据
with open('/root/.openclaw/workspace/skills/order-sync-v2/tmp/orders_result.json') as f:
    data = json.load(f)

store1 = data['store1']
store2 = data['store2']

def normalize_imei(imei):
    """标准化IMEI"""
    return ''.join(imei.split()).upper()

def make_machine(model, spec):
    """组合机器名称"""
    return f"{model} {spec}".strip()

def make_daily_rent_fields(order):
    """生成每日租机明细的字段"""
    imei_clean = normalize_imei(order['imei'])
    surplus = round(order['surplus'], 2)
    return {
        "状态": order['tag'],
        "订单编号": order['orderNo'],
        "下单时间": order['applyStr'],
        "店铺": order['store'],
        "机器": make_machine(order['model'], order['spec']),
        "序列号": imei_clean,
        "身份证": order['idNo'],
        "收货地址": order['address'],
        "姓名": order['name'],
        "租期": order['lease'],
        "应归还时间": order['back_time'],
        "时长/天": str(order['days']),
        "总租金": str(order['totalRent']),
        "已交租": str(order['repaid']),
        "日租金": str(order['daily']),
        "逾期/天": str(order['overdueDays']),
        "剩余应还": str(surplus),
        "备注": order['remark'],
    }

# 输出待写入数据
print(f"一店: {len(store1)} 条")
print(f"二店: {len(store2)} 条")
print()

# 显示每条记录的订单编号和姓名
print("=== 一店待写入 ===")
for o in store1:
    print(f"  {o['orderNo']} | {o['name']} | {normalize_imei(o['imei'])} | 日租金:{o['daily']} | 逾期:{o['overdueDays']}天 | {o['remark']}")

print()
print("=== 二店待写入 ===")
for o in store2:
    print(f"  {o['orderNo']} | {o['name']} | {normalize_imei(o['imei'])} | 日租金:{o['daily']} | 逾期:{o['overdueDays']}天 | {o['remark']}")
