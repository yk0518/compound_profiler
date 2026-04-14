import json
import random
import time
import sys
import os
from playwright.sync_api import sync_playwright, TimeoutError
from config import TARGET_COMPOUND_CLASS

result = []
page_url = 'https://pubchem.ncbi.nlm.nih.gov/#query={search_word}&page={page}'
MAX_RETRIES = 3

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.0 Edg/120.0.0.0',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
]


def on_response(response):
    if '%22start%22:' in response.url and "%22limit%22:10" in response.url and response.status == 200:
        try:
            data = response.json()
            result.append(data)
            print(f"[数据捕获] 页面数据已保存")
        except:
            pass


def scrape_index(page, search_word):
    return page_url.format(page=page, search_word=search_word)


def save_data(data):
    with open('pubchem.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def scrape_single_page(url, browser, page_num, search_word):
    """单页面抓取"""
    retry_count = 0
    context = None

    while retry_count < MAX_RETRIES:
        try:
            delay = random.uniform(10, 20)
            print(f"\n[页面 {page_num}] 等待 {delay:.1f} 秒后请求...")
            time.sleep(delay)

            context_config = {
                'user_agent': random.choice(USER_AGENTS),
                'viewport': {'width': 1920, 'height': 1080},
                'locale': 'zh-CN',
                'timezone_id': 'Asia/Shanghai',
            }

            context = browser.new_context(**context_config)

            context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
                window.chrome = { runtime: {} };
            """)

            page = context.new_page()
            page.set_default_timeout(120000)
            page.on("response", on_response)

            print(f"[页面 {page_num}] 正在抓取: {url} (尝试 {retry_count + 1}/{MAX_RETRIES})")

            # 先访问主页
            print(f"[页面 {page_num}] 先访问主页...")
            try:
                page.goto('https://pubchem.ncbi.nlm.nih.gov/', wait_until='domcontentloaded', timeout=60000)
                time.sleep(random.uniform(2, 4))
            except:
                print(f"[页面 {page_num}] 主页访问超时，直接访问目标页面")

            # 模拟搜索框输入
            try:
                search_box = page.wait_for_selector('input[placeholder*="Search"]', timeout=3000)
                if search_box:
                    search_box.click()
                    time.sleep(random.uniform(0.3, 1.0))
                    search_box.fill(search_word)
                    time.sleep(random.uniform(0.3, 1.0))
                    search_box.press('Enter')
                    time.sleep(random.uniform(2, 4))
            except:
                pass

            # 访问目标页面
            print(f"[页面 {page_num}] 导航到目标页面...")
            page.goto(url, wait_until='networkidle', timeout=90000)

            time.sleep(random.uniform(3, 5))

            # 模拟滚动
            for _ in range(random.randint(1, 2)):
                page.mouse.wheel(0, random.randint(200, 400))
                time.sleep(random.uniform(0.5, 1.0))

            time.sleep(2)

            context.close()
            print(f"[页面 {page_num}] 抓取成功!")
            return True

        except TimeoutError:
            retry_count += 1
            print(f"[页面 {page_num}] Timeout，正在重试... ({retry_count}/{MAX_RETRIES})")
            if context:
                try:
                    context.close()
                except:
                    pass
            time.sleep(random.uniform(15, 30))

        except Exception as e:
            retry_count += 1
            print(f"[页面 {page_num}] Error: {e}")
            if context:
                try:
                    context.close()
                except:
                    pass
            time.sleep(random.uniform(15, 30))

    print(f"[页面 {page_num}] 抓取失败（已达最大重试次数）")
    return False


def crawl_pubchem(start_page, end_page):
    browser = None
    playwright = None

    try:
        print("=" * 60)
        print("PubChem 爬虫启动")
        print("=" * 60)
        print(f"\n[配置] 爬取页面范围: {start_page} - {end_page}")
        print(f"[配置] 总页数: {end_page - start_page + 1}")

        playwright = sync_playwright().start()

        browser = playwright.chromium.launch(
            channel='msedge',
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process',
                '--no-sandbox',
            ]
        )
        print("浏览器启动成功")

        success_count = 0
        total_pages = end_page - start_page + 1

        for page_num in range(start_page, end_page + 1):
            print(f"\n{'=' * 60}")
            current_progress = (page_num - start_page + 1) / total_pages * 100
            print(f"进度: {page_num}/{end_page} ({current_progress:.1f}%)")
            print(f"{'=' * 60}")

            if not browser or not browser.is_connected():
                print("浏览器已断开，正在重新启动...")
                if browser:
                    try:
                        browser.close()
                    except:
                        pass
                browser = playwright.chromium.launch(
                    headless=False,
                    args=['--disable-blink-features=AutomationControlled']
                )
                print("浏览器重新启动成功")

            url = scrape_index(page_num, TARGET_COMPOUND_CLASS)
            success = scrape_single_page(url, browser, page_num, search_word=TARGET_COMPOUND_CLASS)

            if success:
                success_count += 1
            else:
                print(f"[警告] 页面 {page_num} 抓取失败")

            if page_num < end_page:
                rest_time = random.uniform(15, 25)
                print(f"\n[休息] 等待 {rest_time:.1f} 秒后抓取下一页...")
                time.sleep(rest_time)

        print(f"\n{'=' * 60}")
        print(f"抓取完成! 成功: {success_count}/{total_pages}")
        print(f"{'=' * 60}")

        save_data(result)
        print(f"数据已保存到 pubchem.json，共 {len(result)} 条记录")

        cleaned_data = clean_pubchem_data()
        return cleaned_data

    except Exception as e:
        print(f"Main error: {e}")
        import traceback
        traceback.print_exc()

    finally:
        if browser:
            try:
                browser.close()
            except:
                pass
        if playwright:
            try:
                playwright.stop()
            except:
                pass


def clean_pubchem_data():
    """从 PubChem SDQ 格式 JSON 中提取 cid, mf, smiles, mw"""

    with open('pubchem.json', 'r', encoding='utf-8') as f:
        raw_data = json.load(f)

    print(f"\n--- 开始清洗 ---")
    print(f"数据类型: {type(raw_data).__name__}")
    if isinstance(raw_data, list):
        print(f"顶层列表长度: {len(raw_data)}")
        if raw_data and isinstance(raw_data[0], dict):
            print(f"第一个元素的键: {list(raw_data[0].keys())}")

    all_rows = []

    if isinstance(raw_data, list):
        for block in raw_data:
            if not isinstance(block, dict):
                continue
            for output_set in block.get('SDQOutputSet', []):
                all_rows.extend(output_set.get('rows', []))

    elif isinstance(raw_data, dict):
        for output_set in raw_data.get('SDQOutputSet', []):
            all_rows.extend(output_set.get('rows', []))

    print(f"共发现 {len(all_rows)} 条原始记录")

    if not all_rows:
        print("未找到任何数据，请检查 JSON 结构")
        return []

    cleaned_data = []
    skipped = 0

    for item in all_rows:
        if not isinstance(item, dict):
            skipped += 1
            continue

        smiles = item.get('smiles')
        if not smiles or not smiles.strip():
            skipped += 1
            continue

        record = {
            'cid': int(item['cid']) if item.get('cid') else None,
            'mf': item.get('mf'),
            'smiles': smiles.strip(),
            'mw': float(item['mw']) if item.get('mw') else None,
            'source': 'pubchem'
        }
        cleaned_data.append(record)

    # 去重
    seen = set()
    unique_data = []
    for rec in cleaned_data:
        if rec['smiles'] not in seen:
            seen.add(rec['smiles'])
            unique_data.append(rec)

    duplicates = len(cleaned_data) - len(unique_data)

    with open('cleaned_pubchem.json', 'w', encoding='utf-8') as f:
        json.dump(unique_data, f, ensure_ascii=False, indent=4)

    print(f"\n--- 清洗统计 ---")
    print(f"原始记录:       {len(all_rows)}")
    print(f"有效记录:       {len(cleaned_data)}")
    print(f"去重后:         {len(unique_data)}")
    print(f"跳过(无SMILES):  {skipped}")
    print(f"去除重复:       {duplicates}")
    print(f"已保存至:       cleaned_pubchem.json")

    return unique_data


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == 'clean':
        clean_pubchem_data()
    else:
        start = int(input("请输入起始页码: "))
        end = int(input("请输入结束页码: "))
        crawl_pubchem(start, end)