#!/usr/bin/env python3
"""在一店和二店的所有Tab中搜索李好"""
import asyncio, json
from playwright.async_api import async_playwright

USERNAME = "13246782524"; PASSWORD = "782524"
LOGIN_URL = "https://merchant.woaizuji.com/#/login"
ORDER_URL = "https://merchant.woaizuji.com/#/orderList"

async def close_popups(page):
    for _ in range(3):
        try:
            await page.click('text=稍后再付', timeout=1500)
            await asyncio.sleep(0.3)
        except: pass

async def get_orders_by_tab(page):
    """获取当前Tab所有订单"""
    await asyncio.sleep(3)
    orders = await page.evaluate('''
        () => {
            function findOrderList(comp) {
                if (!comp) return null;
                if (comp.orderListData && Array.isArray(comp.orderListData)) return comp.orderListData;
                if (comp.$children) for (let c of comp.$children) { const r = findOrderList(c); if (r) return r; }
                return null;
            }
            const app = document.querySelector('#app');
            return findOrderList(app && app.__vue__) || [];
        }
    ''')
    return orders

async def query_store(page, store_btn_index, store_name):
    """进指定店铺查所有Tab"""
    print(f"\n{'='*50}")
    print(f"进入店铺: {store_name} (按钮索引: {store_btn_index})")
    
    # 点击进入店铺按钮
    await page.evaluate(f'''
        () => {{
            const btns = document.querySelectorAll('button');
            let count = 0;
            btns.forEach(b => {{
                if (b.textContent.includes('进入店铺')) {{
                    count++;
                    if (count === {store_btn_index}) b.click();
                }}
            }});
        }}
    ''')
    await asyncio.sleep(5)
    await page.keyboard.press('Escape')
    await asyncio.sleep(1)
    await close_popups(page)
    
    await page.goto(ORDER_URL)
    await asyncio.sleep(5)
    
    tabs_to_query = [
        ('待归还', '待归还\\d+'),
        ('已归还', '已归还\\d+'),
        ('进行中', '进行中\\d+'),
    ]
    
    found = []
    for tab_name, tab_match in tabs_to_query:
        try:
            await page.evaluate(f'''
                () => {{
                    const spans = document.querySelectorAll('span');
                    for (let s of spans) {{
                        if (s.textContent.match(/{tab_match}/)) {{ s.click(); return; }}
                    }}
                }}
            ''')
            orders = await get_orders_by_tab(page)
            print(f"  [{tab_name}] {len(orders)} 条")
            
            for o in orders:
                imei = o.get('imei', '').upper().replace(' ', '').replace('\u2006', '')
                name = o.get('realName', '')
                if '李好' in name or '5WTZN880024JHU' in imei:
                    print(f"  *** 找到了! ***")
                    print(f"  {json.dumps(o, ensure_ascii=False)}")
                    found.append((store_name, tab_name, o))
        except Exception as e:
            print(f"  [{tab_name}] 出错: {e}")
    
    return found

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
        page = await browser.new_page()
        
        await page.goto(LOGIN_URL, wait_until='networkidle', timeout=45000)
        await asyncio.sleep(2)
        await close_popups(page)
        await page.fill('input[placeholder="请输入手机号码"]', USERNAME)
        await page.fill('input[placeholder="请输入密码"]', PASSWORD)
        await page.click('button:has-text("登  录")')
        await asyncio.sleep(3)
        
        # 检查是否需要重新登录
        try:
            await page.locator('button:has-text("进入店铺")').first.wait_for(timeout=2000)
        except:
            await page.fill('input[placeholder="请输入手机号码"]', USERNAME)
            await page.fill('input[placeholder="请输入密码"]', PASSWORD)
            await page.click('button:has-text("登  录")')
            await asyncio.sleep(5)
        
        await close_popups(page)
        
        # 先列出两个店铺
        print("=== 搜索两个店铺 ===")
        found = []
        found.extend(await query_store(page, 1, '二店(按钮1)'))
        found.extend(await query_store(page, 2, '一店(按钮2)'))
        
        print(f"\n\n=== 搜索结果汇总 ===")
        if not found:
            print("在所有Tab中均未找到李好和5WTZN880024JHU")
        else:
            for store, tab, o in found:
                print(f"[{store}][{tab}] {json.dumps(o, ensure_ascii=False)}")
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
