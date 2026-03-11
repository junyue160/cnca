#!/usr/bin/env python3
"""
一键完成：用本机 Chrome 打开 CNCA 报告页，自动点击「认证机构业务情况」，
等 3 秒后抓取「认证机构业务统计表」的「认证类别」「认证项目名称」并输出为表格。
无需人工点击或按回车。

用法：
  python3 fetch_cnca_with_persistent_profile.py
  python3 fetch_cnca_with_persistent_profile.py --headless   # 无头模式（后台跑）

依赖: 本机已安装 Chrome；pip install playwright
"""
import argparse
import os
import sys

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("请先安装: pip install playwright")
    sys.exit(1)

# 持久化配置目录（Cookie 等会保存在此，供后续无头复用）
PROFILE_DIR = os.path.join(os.path.dirname(__file__), ".cnca_browser_profile")
# 使用你提供的完整 URL（rzjgName 已 URL 编码）
URL = (
    "http://cx.cnca.cn/CertECloud/annual/casYearReportDetail"
    "?batchNo=31231C40FA8E3EC7E0638005A8C05297"
    "&rzjgId=CNCA-R-2002-001"
    "&rzjgName=%E4%B8%AD%E5%9B%BD%E8%B4%A8%E9%87%8F%E8%AE%A4%E8%AF%81%E4%B8%AD%E5%BF%83%E6%9C%89%E9%99%90%E5%85%AC%E5%8F%B8"
    "&year=2024"
    "&accessoryPath=/NDBGFJ/2024/401060/1742171429818356.pdf"
    "&id=1"
)


def run(headless: bool):
    with sync_playwright() as p:
        # 使用本机安装的 Chrome（channel=chrome），以应用你的安全设置
        context = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=headless,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled"] if headless else [],
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="zh-CN",
            ignore_https_errors=True,
        )
        page = context.pages[0] if context.pages else context.new_page()

        # 打开页面并等待加载（含反爬脚本、二次跳转）
        page.goto(URL, wait_until="load", timeout=45000)
        page.wait_for_load_state("load", timeout=15000)
        page.wait_for_timeout(8000)

        # 等待「认证机构业务情况」链接出现（真实内容加载完成后再点）
        link = page.get_by_text("认证机构业务情况", exact=False).first
        link.wait_for(state="visible", timeout=40000)
        link.click(timeout=5000)
        # 等 3 秒后下方展示「认证机构业务统计表」
        page.wait_for_timeout(3000)

        # 解析表格
        rows_data = []
        for table in page.query_selector_all("table"):
            header_cells = table.query_selector_all("thead th, tr:first-child th, tr:first-child td")
            if not header_cells and table.query_selector_all("tr"):
                header_cells = table.query_selector_all("tr")[0].query_selector_all("th, td")
            headers = [c.inner_text().strip() for c in header_cells] if header_cells else []
            idx_cat = idx_name = None
            for i, h in enumerate(headers):
                if "认证类别" in h:
                    idx_cat = i
                if "认证项目名称" in h:
                    idx_name = i
            if idx_cat is None or idx_name is None:
                continue
            body_rows = table.query_selector_all("tbody tr") or table.query_selector_all("tr")[1:]
            for row in body_rows:
                cells = [c.inner_text().strip() for c in row.query_selector_all("th, td")]
                if len(cells) > max(idx_cat, idx_name):
                    cat = cells[idx_cat] if idx_cat < len(cells) else ""
                    name = cells[idx_name] if idx_name < len(cells) else ""
                    if cat or name:
                        rows_data.append((cat, name))
            if rows_data:
                break

        context.close()
        # persistent context 关闭即退出，无需单独 browser.close()

    if rows_data:
        print("\n| 认证类别 | 认证项目名称 |")
        print("|----------|--------------|")
        for cat, name in rows_data:
            cat_esc = cat.replace("|", "\\|")
            name_esc = name.replace("|", "\\|")
            print(f"| {cat_esc} | {name_esc} |")
        print(f"\n共 {len(rows_data)} 条。")
    else:
        print("未解析到表格（可能页面未加载完或需在浏览器中通过验证）。")
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description="CNCA 认证机构业务统计表抓取（一键自动完成）")
    ap.add_argument("--headless", action="store_true", help="无头模式，不弹出浏览器窗口")
    args = ap.parse_args()
    run(headless=args.headless)


if __name__ == "__main__":
    main()
