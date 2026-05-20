# 飞书表格配置

## 一店每日租机明细
- **URL**: https://dcnojjowssqn.feishu.cn/base/SbcIbQwdJatYLCsX9trcKyaAnDN
- **app_token**: `SbcIbQwdJatYLCsX9trcKyaAnDN`
- **table_id**: `tblxps7TORVxnkj2`

### 字段映射
| 飞书字段 | 数据来源 | 说明 |
|----------|----------|------|
| 状态 | `tag` | "待归还" |
| 订单编号 | `rentRecordNo` | SA26...格式 |
| 下单时间 | `applyTime` | 毫秒时间戳→YYYY/MM/DD HH:MM |
| 店铺 | 固定值 | "拍易租数码租赁" |
| 机器 | `materielModelName` + `materielSpecName` | 型号+规格 |
| 序列号 | `imei` | 去除空格转大写 |
| 身份证 | `idNo` | |
| 收货地址 | `address` | |
| 姓名 | `realName` | |
| 租期 | `leaseTermRange` | 解析为 start ~ end |
| 应归还时间 | 解析 `leaseTermRange` | YYYY-MM-DD |
| 时长/天 | 解析 `leaseTermRange` | 共X天 |
| 总租金 | `totalRentAmount` | |
| 已交租 | `alreadyAmount` | |
| 日租金 | calc_daily_rent() | 计算得出 |
| 逾期/天 | `overDueDays` | |
| 剩余应还 | `totalRentAmount - alreadyAmount` | |
| 备注 | "已逾期"或"" | `overDueDays>0`填"已逾期" |

---

## 二店每日租机明细
- **URL**: https://dcnojjowssqn.feishu.cn/base/RKOkbBg2maNjgKs6LKCcbmGWnEc
- **app_token**: `RKOkbBg2maNjgKs6LKCcbmGWnEc`
- **table_id**: `tblldoIf6v91urjI`

### 字段映射
（同上，店铺值改为"拍易租二店"）

---

## 设备盈利追踪表
- **URL**: https://bcn6vdcbvyic.feishu.cn/base/Ns84bk3vdaRzAFsNqO8cAXe6nrb
- **app_token**: `Ns84bk3vdaRzAFsNqO8cAXe6nrb`
- **table_id**: `tbl8cOYP7ztXlcU1`

### 字段映射
| 飞书字段 | 说明 |
|----------|------|
| 客户 | 客户姓名 |
| 序列号 | IMEI |
| 设备型号 | 机器名称 |
| 订单编号 | 订单号 |
| 租期 | 格式：YYYY-MM-DD ~ YYYY-MM-DD |
| 时长 | 租期天数 |
| 日租金 | 当前日租金 |
| 采购价 | （如有）|
| XX日 | 当天日期列，如"11日" |

### 更新规则
1. **仅处理正常在租订单**（overDueDays = 0）
2. 按序列号匹配已有记录（忽略大小写）
3. 匹配到：
   - 订单编号变了 → 换客户/续租，更新：客户、订单编号、租期、时长、日租金 + 当天日期列
   - 订单编号没变 → 只更新当天日期列
4. 匹配不到 → 新建记录
5. **逾期订单（overDueDays > 0）→ 不写入追踪表**，只写入每日租机明细表（备注填"已逾期"，日租金填0）

### ⚠️ 重要规则
- **设备盈利追踪表只追踪正常在租设备**
- 逾期订单：日租金=0，但不要写入追踪表（占记录、无统计价值）
- 安泓儒(5WTZN2Q002Y8L5) 例外：逾期但日租金仍按 9.13 正常写入追踪表

### IMEI前缀问题
部分设备在飞书表中存为LBGLA前缀（应为IBGLA），如：
- 张磊: IBGLA250238XTR
- 朱喜峰: IBGLA2505SHJ4Y

匹配时取IMEI后10位数字比较，或同时搜索两种前缀。
