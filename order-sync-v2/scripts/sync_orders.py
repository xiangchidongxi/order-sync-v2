#!/usr/bin/env python3
"""
爱租机订单同步脚本 v2
持久化存储于 workspace/scripts/
"""
import asyncio
import json
import re
import sys
import os
from datetime import datetime, date
from zoneinfo import ZoneInfo

# 持久化路径
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

TZ = ZoneInfo('Asia/Shanghai')
TODAY = date.today()
TODAY_STR = TODAY.strftime('%Y-%m-%d')
TODAY_COL = TODAY.strftime('%d日')

LOGIN_URL = "https://merchant.woaizuji.com/#/login"
ORDER_URL = "https://merchant.woaizuji.com/#/orderList"
USERNAME = "13246782524"
PASSWORD = "782524"

# 特殊日租金订单
SPECIAL_RENT = {
    '5WTZN2Q002Y8L5': 9.13,   # 安泓儒（逾期但按9.13结算）
    '5WTZN3X002L8DZ': 16.27,  # 吴兴彪
}

async def close_popups(page):
    """关闭所有弹窗"""
    try:
        for _ in range(3):
            await page.click('text=稍后再付', timeout=1500)
            await asyncio.sleep(0.3)
    except:
        pass

def parse_lease(lease_range):
    """解析租期字符串，返回 (开始日期, 结束日期, 天数, 开始date, 结束date)"""
    if not lease_range or '至' not in lease_range:
        return '', '', 0, None, None
    parts = lease_range.split('至')
    start_str = parts[0].strip()
    end_part = parts[1]
    end_str = end_part.split('(')[0].strip()
    days = int(re.search(r'共(\d+)天', end_part).group(1))
    start_date = datetime.strptime(start_str, '%Y-%m-%d').date()
    end_date = datetime.strptime(end_str, '%Y-%m-%d').date()
    return start_str, end_str, days, start_date, end_date

def calc_daily_rent(o, today_date):
    """计算日租金"""
    imei = o.get('imei', '').replace(' ', '').upper()
    
    # 1. 特殊订单直接返回
    if imei in SPECIAL_RENT:
        return SPECIAL_RENT[imei]
    
    # 2. 逾期订单返回0
    over_due_days = o.get('overDueDays', 0) or 0
    if over_due_days > 0:
        return 0
    
    # 3. 检查是否在租期内（按字面日期判断）
    lease_range = o.get('leaseTermRange', '')
    if '至' in lease_range:
        parts = lease_range.split('至')
        start_str = parts[0].strip()
        end_part = parts[1]
        end_str = end_part.split('(')[0].strip()
        try:
            start_date = datetime.strptime(start_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_str, '%Y-%m-%d').date()
            if not (start_date <= today_date <= end_date):
                return 0
        except:
            return 0
    
    # 4. 计算日租金
    lease_term = o.get('leaseTerm', 1)
    if lease_term > 1:
        return calc_daily_rent_multi(o)
    else:
        return calc_daily_rent_single(o)

def calc_daily_rent_single(o):
    """单期日租金 = (总租金 - 优惠) / 租期天数"""
    total_rent = o.get('totalRentAmount', 0) or 0
    coupon = o.get('couponAmount', 0) or 0
    days = o.get('leaseTermDays', 0) or 0
    if days <= 0:
        return 0
    return round((total_rent - coupon) / days, 2)

def calc_daily_rent_multi(o):
    """多期日租金计算"""
    total_rent = o.get('totalRentAmount', 0) or 0
    already = o.get('alreadyAmount', 0) or 0
    paid_deposit = o.get('paidDepositSupplementAmount', 0) or 0
    late_fee = o.get('lateFeeAmount', 0) or 0
    lease_term = o.get('leaseTerm', 1)
    
    orig = o.get('originalTotalAmount', 0) or 0
    diff = abs(orig - total_rent)
    if diff <= 2:
        used_amount = orig
    elif orig < total_rent:
        used_amount = total_rent
    else:
        used_amount = orig
    
    per_stage = used_amount / lease_term
    actual_paid = already - paid_deposit - late_fee
    remainder = actual_paid % per_stage
    paid_stages = actual_paid / per_stage
    
    if paid_stages < 1:
        return round(remainder / 30, 2)
    else:
        return round(per_stage / 30, 2)

async def is_logged_in(page):
    """检查是否已登录（有进入店铺按钮）"""
    try:
        await page.locator('button:has-text("进入店铺")').first.wait_for(timeout=2000)
        return True
    except:
        return False

async def login_and_get_orders(page, store_idx, store_name):
    """抓取指定店铺的订单"""
    print(f"[{store_name}] 开始抓取...")
    
    # 1. 访问登录页
    await page.goto(LOGIN_URL, wait_until='networkidle', timeout=45000)
    await asyncio.sleep(2)
    await close_popups(page)
    
    # 2. 登录（首次）
    await page.fill('input[placeholder="请输入手机号码"]', USERNAME)
    await page.fill('input[placeholder="请输入密码"]', PASSWORD)
    await page.click('button:has-text("登  录")')
    await asyncio.sleep(3)
    
    # 3. 检查是否需要验证码（登录后还有登录按钮说明需要验证码）
    if not await is_logged_in(page):
        print(f"[{store_name}] 需要验证码，重新输入账号密码...")
        await page.fill('input[placeholder="请输入手机号码"]', USERNAME)
        await page.fill('input[placeholder="请输入密码"]', PASSWORD)
        await page.click('button:has-text("登  录")')
        await asyncio.sleep(5)
    
    await close_popups(page)
    
    # 4. 进入店铺（JS点击）
    btn_index = 2 if store_idx == 1 else 1
    print(f"[{store_name}] 进入店铺，点击第{btn_index}个按钮...")
    await page.evaluate(f'''
        () => {{
            const btns = document.querySelectorAll('button');
            let count = 0;
            btns.forEach(b => {{
                if (b.textContent.includes('进入店铺')) {{
                    count++;
                    if (count === {btn_index}) b.click();
                }}
            }});
        }}
    ''')
    await asyncio.sleep(5)
    
    # 5. 按Escape关弹窗
    await page.keyboard.press('Escape')
    await asyncio.sleep(1)
    await close_popups(page)
    
    # 6. 导航到订单页
    await page.goto(ORDER_URL)
    await asyncio.sleep(5)
    
    # 7. 点击"待归还XX"切换状态
    await page.evaluate('''
        () => {
            const spans = document.querySelectorAll('span');
            for (let s of spans) {
                if (s.textContent.match(/待归还\\d+/)) {
                    s.click();
                    break;
                }
            }
        }
    ''')
    await asyncio.sleep(3)
    
    # 8. 从Vue获取数据
    orders = await page.evaluate('''
        () => {
            function findOrderList(comp) {
                if (!comp) return null;
                if (comp.orderListData && Array.isArray(comp.orderListData)) {
                    return comp.orderListData;
                }
                if (comp.$children) {
                    for (let child of comp.$children) {
                        const result = findOrderList(child);
                        if (result) return result;
                    }
                }
                return null;
            }
            const app = document.querySelector('#app');
            return findOrderList(app && app.__vue__) || [];
        }
    ''')
    print(f"[{store_name}] 第1页: {len(orders)} 条")
    
    all_orders = list(orders)
    
    # 9. 翻页
    page_num = 2
    while True:
        await asyncio.sleep(1)
        has_next = await page.evaluate('''
            () => {
                const pager = document.querySelector('.el-pagination');
                if (!pager) return false;
                const nextBtn = pager.querySelector('.btn-next');
                return nextBtn && !nextBtn.disabled;
            }
        ''')
        if not has_next:
            print(f"[{store_name}] 翻页结束")
            break
        
        await page.evaluate('''
            () => {
                const pager = document.querySelector('.el-pagination');
                const nextBtn = pager.querySelector('.btn-next');
                if (nextBtn) nextBtn.click();
            }
        ''')
        await asyncio.sleep(3)
        
        orders_pg = await page.evaluate('''
            () => {
                function findOrderList(comp) {
                    if (!comp) return null;
                    if (comp.orderListData && Array.isArray(comp.orderListData)) {
                        return comp.orderListData;
                    }
                    if (comp.$children) {
                        for (let child of comp.$children) {
                            const result = findOrderList(child);
                            if (result) return result;
                        }
                    }
                    return null;
                }
                const app = document.querySelector('#app');
                return findOrderList(app && app.__vue__) || [];
            }
        ''')
        print(f"[{store_name}] 第{page_num}页: {len(orders_pg)} 条")
        all_orders.extend(orders_pg)
        page_num += 1
    
    return all_orders

def process_order(o, store):
    """处理单条订单数据"""
    start_str, end_str, days, _, _ = parse_lease(o.get('leaseTermRange', ''))
    bt_str = ''
    if o.get('applyTime'):
        bt = o.get('applyTime', 0) // 1000
        bt_str = datetime.fromtimestamp(bt, tz=TZ).strftime('%Y/%m/%d %H:%M')
    
    daily = calc_daily_rent(o, TODAY)
    over_due_days = o.get('overDueDays', 0) or 0
    imei = o.get('imei', '').replace(' ', '').upper()
    
    return {
        'tag': o.get('tag', '待归还'),
        'orderNo': o.get('rentRecordNo', ''),
        'applyStr': bt_str,
        'store': store,
        'model': o.get('materielModelName', ''),
        'spec': o.get('materielSpecName', ''),
        'imei': imei,
        'idNo': o.get('idNo', ''),
        'address': o.get('address', ''),
        'name': o.get('realName', ''),
        'lease': f"{start_str} ~ {end_str}" if start_str and end_str else '',
        'leaseRange': o.get('leaseTermRange', ''),  # 保留原始格式用于计算
        'back_time': end_str,
        'days': days,
        'totalRent': o.get('totalRentAmount', 0) or 0,
        'repaid': o.get('alreadyAmount', 0) or 0,
        'daily': daily,
        'overdueDays': over_due_days,
        'surplus': (o.get('totalRentAmount', 0) or 0) - (o.get('alreadyAmount', 0) or 0),
        'remark': '已逾期' if over_due_days > 0 else '',
        # 多期计算所需字段
        'leaseTerm': o.get('leaseTerm', 1),
        'originalTotalAmount': o.get('originalTotalAmount', 0) or 0,
        'couponAmount': o.get('couponAmount', 0) or 0,
        'paidDepositSupplementAmount': o.get('paidDepositSupplementAmount', 0) or 0,
        'lateFeeAmount': o.get('lateFeeAmount', 0) or 0,
    }

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
        context = await browser.new_context(viewport={'width': 1280, 'height': 800})
        page = await context.new_page()
        
        # 一店
        orders_1_raw = await login_and_get_orders(page, 1, '一店')
        print(f"一店合计: {len(orders_1_raw)} 条\n")
        
        # 二店
        orders_2_raw = await login_and_get_orders(page, 2, '二店')
        print(f"二店合计: {len(orders_2_raw)} 条\n")
        
        await browser.close()
    
    # 处理数据
    processed_1 = [process_order(o, '拍易租数码租赁') for o in orders_1_raw]
    processed_2 = [process_order(o, '拍易租二店') for o in orders_2_raw]
    
    # 保存结果
    result = {
        'store1': processed_1,
        'store2': processed_2,
        'today': TODAY_STR,
        'today_col': TODAY_COL,
    }
    
    output_path = os.path.join(PROJECT_ROOT, 'tmp', 'orders_result.json')
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"保存完成: {len(processed_1)} 条一店, {len(processed_2)} 条二店")
    print(f"今日: {TODAY_STR}, 列名: {TODAY_COL}")
    print(f"结果文件: {output_path}")

if __name__ == '__main__':
    # 动态导入 playwright
    from playwright.async_api import async_playwright
    
    asyncio.run(main())
