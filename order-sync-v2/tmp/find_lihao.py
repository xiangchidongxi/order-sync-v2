#!/usr/bin/env python3
"""搜索李好和5WTZN880024JHU"""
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
        
        # 列出所有进入店铺按钮
        print("=== 所有进入店铺按钮 ===")
        store_buttons = await page.evaluate('''
            () => {
                const btns = document.querySelectorAll('button');
                let result = [];
                btns.forEach((b, i) => {
                    if (b.textContent.includes('进入店铺')) {
                        result.push({index: i, text: b.textContent.trim()});
                    }
                });
                return result;
            }
        ''')
        for b in store_buttons:
            print(f"  按钮{b['index']}: {b['text']}")
        
        # 进入第一个店铺
        print("\\n=== 进入第1个店铺 ===")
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
        
        # 列出页面上的所有tab
        print("\\n=== 页面Tab ===")
        tabs = await page.evaluate('''
            () => {
                const result = [];
                // 查找所有包含数字的span（Tab元素）
                document.querySelectorAll('*').forEach(el => {
                    if (el.children.length === 0 && el.textContent && el.textContent.match(/^[已待在]+归还\\d+$/)) {
                        result.push(el.textContent.trim());
                    }
                });
                return [...new Set(result)];
            }
        ''')
        print("Tabs:", tabs)
        
        await page.goto(ORDER_URL)
        await asyncio.sleep(5)
        
        # 获取所有订单（遍历所有Tab）
        all_results = {}
        
        # 先尝试获取所有可见tab的内容
        for tab_pattern in ['待归还\\d+', '已归还\\d+', '进行中\\d+', '已取消\\d+']:
            try:
                await page.evaluate(f'''
                    () => {{
                        const spans = document.querySelectorAll('span');
                        for (let s of spans) {{
                            if (s.textContent.match(/{tab_pattern}/)) {{
                                s.click();
                                return;
                            }}
                        }}
                    }}
                ''')
                await asyncio.sleep(3)
                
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
                
                tab_name = tab_pattern.split('\\d+')[0]
                all_results[tab_pattern] = orders
                print(f"\\n[{tab_pattern}] {len(orders)} 条")
                for o in orders:
                    imei = o.get('imei', '').upper().replace(' ', '').replace('\\u2006', '')
                    name = o.get('realName', '')
                    print(f"  {name} | {imei} | {o.get('materielModelName','')}")
            except Exception as e:
                print(f"[{tab_pattern}] 出错: {e}")
        
        # 搜索李好
        print("\\n=== 搜索结果 ===")
        for tab, orders in all_results.items():
            for o in orders:
                imei = o.get('imei', '').upper().replace(' ', '').replace('\\u2006', '')
                name = o.get('realName', '')
                if '李好' in name or '5WTZN880024JHU' in imei:
                    print(f"找到了! [{tab}] {json.dumps(o, ensure_ascii=False)}")
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())