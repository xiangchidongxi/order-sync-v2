---
name: order-sync-v2
description: 爱租机订单同步自动化。触发条件：(1)用户说"同步订单"，(2) cron定时任务触发订单同步，(3) 用户要求抓取/同步爱租机订单。功能：从爱租机商户后台抓取一店+二店待归还订单 → 计算日租金 → 写入飞书每日租机明细表 → 更新设备盈利追踪表。账号13246782524/782524，支持验证码绕过（重新输入账号密码）。
---

# 订单同步 v2

## 快速执行

用户说"同步订单"时，执行以下流程：

```
1. 运行 sync_orders.py 抓取数据
2. 读取 `skills/order-sync-v2/tmp/orders_result.json`
3. 批量写入飞书一店、二店每日租机明细
4. 匹配更新设备盈利追踪表
5. 输出结果摘要
```

## 脚本执行

```bash
cd /root/.openclaw/workspace/skills/order-sync-v2
xvfb-run -a python3 scripts/sync_orders.py
```

结果自动保存到 `skills/order-sync-v2/tmp/orders_result.json`

## 飞书表格配置

详见 [references/feishu_tables.md](references/feishu_tables.md)
- 一店每日租机明细
- 二店每日租机明细
- 设备盈利追踪表

## 日租金计算

详见 [references/rent_rules.md](references/rent_rules.md)

关键规则：
- 安泓儒(5WTZN2Q002Y8L5)：9.13（逾期但正常结算）
- 逾期订单：日租金=0
- 不在租期内：日租金=0

## 验证码绕过

爱租机登录可能遇到验证码，绕过方法：
1. 重新输入手机号+密码
2. 再次点击登录
3. 验证码自动失效

## 写入流程

### 1. 写入每日租机明细
- 按订单编号查重（已存在则跳过）
- 批量创建记录

### 2. 更新设备盈利追踪表
- 按IMEI匹配（忽略大小写）
- 匹配到：更新当天日期列（日租金或0）
- 匹配不到：新建记录

## 输出格式

同步完成后输出：
```
✅ 同步完成 (日期)
- 一店：X条（正常Y条/逾期Z条）
- 二店：X条（正常Y条/逾期Z条）
- 设备盈利追踪表：更新X条/新建X条
```
