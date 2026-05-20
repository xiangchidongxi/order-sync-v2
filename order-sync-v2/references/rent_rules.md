# 日租金计算规则

## 特殊订单（固定值）
| 序列号 | 客户 | 日租金 | 说明 |
|--------|------|--------|------|
| 5WTZN2Q002Y8L5 | 安泓儒 | 9.13 | 逾期但按9.13结算 |
| 5WTZN3X002L8DZ | 吴兴彪 | 16.27 | 多期订单 |

## 计算顺序
1. **特殊订单** → 直接返回固定值
2. **overDueDays > 0** → 返回 0
3. **不在租期内**（今天 < 开始 或 今天 > 结束）→ 返回 0
4. **在租期内** → 正常计算

## 租期解析
租期字符串格式：`"2026-03-17至2026-06-14(共90天)"`
- 开始日期 = 字面第一个日期（直接解析，不是计算出来）
- 结束日期 = 字面第二个日期
- 天数 = 括号内数字

**重要**：不要用"结束日期 - 天数"来计算开始日期！

## 单期订单（leaseTerm = 1）
```
日租金 = (总租金 - 优惠) / 租期天数
```

## 多期订单（leaseTerm > 1）
```python
# 1. 确定计算基准金额
orig = originalTotalAmount  # 原始总租金
total = totalRentAmount     # 实际总租金
diff = abs(orig - total)
if diff <= 2:
    used_amount = orig
elif orig < total:
    used_amount = total
else:
    used_amount = orig

# 2. 计算每期租金
per_stage = used_amount / lease_term

# 3. 计算实际已付
actual_paid = alreadyAmount - paidDepositSupplementAmount - lateFeeAmount

# 4. 计算余数（用于判断是否有优惠券）
remainder = actual_paid % per_stage
# 逻辑：50 < remainder < per_stage → 有优惠券

# 5. 计算日租金
paid_stages = actual_paid / per_stage
if paid_stages < 1:
    # 第一期：用 remainder 计算（日租金 = 剩余金额 / 30）
    日租金 = remainder / 30
else:
    # 超过第一期：用 per_stage 计算（日租金 = 每期金额 / 30）
    日租金 = per_stage / 30
```

## 字段对应
| 字段 | API名 |
|------|-------|
| 总租金 | totalRentAmount |
| 优惠 | couponAmount |
| 租期天数 | leaseTermDays |
| 已付金额 | alreadyAmount |
| 押金 | paidDepositSupplementAmount |
| 滞纳金 | lateFeeAmount |
| 原总租金 | originalTotalAmount |
| 期数 | leaseTerm |
| 逾期天数 | overDueDays |
| 租期范围 | leaseTermRange |
