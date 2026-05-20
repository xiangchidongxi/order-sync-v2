#!/usr/bin/env python3
"""查已归还Tab"""
import asyncio
import json
from playwright.async_api import async_playwright

USERNAME = "13246782524"
PASSWORD = "782524"
LOGIN_URL = "https://merchant.woaizuji.com/#/login"
ORDER_URL = "https://merchant.woaizuji.com/#/orderList"

async def close_popups(page):
    try:
        for _ in range(3):
            await page.click('text=稍后再付', timeout=1500)
            await asyncio.sleep(0.3)
    except: pass

async def is_logged_in(page):
    try:
        await page.locator('button:has-text("进入店铺")').first.wait_for(timeout=2000)
        return True
    except:
        return False

async def get_orders_in_tab(page, tab_name, tab_match):
    """查指定Tab"""
    await asyncio.sleep(2)
    # 点击对应tab
    await page.evaluate(f'''
        () => {{
            const spans = document.querySelectorAll('span');
            for (let s of spans) {{
                if (s.textContent.match(/{tab_match}/)) {{
                    s.click();
                    return;
                }}
            }}
        }}
    ''')
    await asyncio.sleep(3)
    
    # 获取订单数据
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
    return orders

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
        context = await browser.new_context(viewport={'width': 1280, 'height': 800})
        page = await context.new_page()
        
        # 登录
        await page.goto(LOGIN_URL, wait_until='networkidle', timeout=45000)
        await asyncio.sleep(2)
        await close_popups(page)
        await page.fill('input[placeholder="请输入手机号码"]', USERNAME)
        await page.fill('input[placeholder="请输入密码"]', PASSWORD)
        await page.click('button:has-text("登  录")')
        await asyncio.sleep(3)
        
        if not await is_logged_in(page):
            await page.fill('input[placeholder="请输入手机号码"]', USERNAME)
            await page.fill('input[placeholder="请输入密码"]', PASSWORD)
            await page.click('button:has-text("登  录")')
            await asyncio.sleep(5)
        
        await close_popups(page)
        
        # 进一店
        await page.evaluate('''
            () => {
                const btns = document.querySelectorAll('button');
                let count = 0;
                btns.forEach(b => {
                    if (b.textContent.includes('进入店铺')) {
                        count++;
                        if (count === 1) b.click();
                    }
                });
            }
        ''')
        await asyncio.sleep(5)
        await page.keyboard.press('Escape')
        await asyncio.sleep(1)
        await close_popups(page)
        
        # 导航到订单页
        await page.goto(ORDER_URL)
        await asyncio.sleep(5)
        
        # 先看看有哪些tab
        tabs = await page.evaluate('''
            () => {
                const spans = document.querySelectorAll('span');
                let tabs = [];
                for (let s of spans) {
                    if (s.textContent.match(/\\d+/)) {
                        tabs.push(s.textContent.trim());
                    }
                }
                return [...new Set(tabs)].slice(0, 20);
            }
        ''')
        print("发现的所有Tab:", tabs)
        
        # 查所有可能的Tab
        all_tabs = [
            ('待归还', '待归还\\d+'),
            ('已归还', '已归还\\d+'),
            ('进行中', '进行中\\d+'),
            ('已取消', '已取消\\d+'),
            ('全部', '全部订单'),
            ('已逾期', '已逾期\\d+'),
        ]
        
        for tab_name, tab_match in all_tabs:
            try:
                orders = await get_orders_in_tab(page, tab_name, tab_match)
                if orders:
                    print(f"\\n【{tab_name}】共 {len(orders)} 条:")
                    for o in orders:
                        name = o.get('realName', '')
                        imei = o.get('imei', '').upper().replace(' ', '')
                        if '李好' in name or '5WTZN880024JHU' in imei:
                            print(f"  *** 找到了! ***")
                        print(f"  {name} | IMEI: {o.get('imei')} | {o.get('materielModelName','')}")
            except Exception as e:
                print(f"  [{tab_name}] 出错: {e}")
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
