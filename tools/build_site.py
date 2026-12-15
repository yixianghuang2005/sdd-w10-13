"""W14：產生要部署到 GitHub Pages 的展示網站（老師提供，請勿修改）。

GitHub Pages 只能放「靜態網頁」，不能在伺服器上執行 Python。所以 CD 在部署前，
先在 GitHub 的電腦上「真的執行一次我們的系統」：
1. 建立一個暫時的資料庫，放入示範資料
2. 把下面 DEMO 裡的幾句話，一句一句交給 service.handle_message() 處理（AI 用關鍵字版）
3. 把系統的回覆、統計表、版本資訊，套進 site/template.html，寫成 _site/index.html

所以你改了 config、service、ai_parser，網站上的回覆和統計表就會跟著改變。

本機試跑：python tools/build_site.py      → 打開 _site/index.html 就能看到網站長什麼樣子
（_site 是產生出來的資料夾，套件的 .gitignore 已經排除它，不會被 commit）
"""
import html
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import ai_parser      # noqa: E402
import repository     # noqa: E402
import service        # noqa: E402

OUT = os.path.join(ROOT, "_site")
TEMPLATE = os.path.join(ROOT, "site", "template.html")

DEMO_ITEMS = [("雨傘", "圖書館", "黑色折疊傘"), ("水壺", "餐廳", "藍色保溫瓶"), ("學生證", "教室", "")]
DEMO = [                                   # (使用者說的話, 認領人姓名)
    ("我在圖書館撿到一把雨傘", ""),
    ("我在圖書館撿到一把傘", ""),
    ("我在操場撿到一件雨衣", ""),
    ("有人撿到雨傘嗎", ""),
    ("我要認領 1 號", "小明"),
]


def version_info():
    sha = os.environ.get("COMMIT_SHA") or os.environ.get("GITHUB_SHA") or "local"
    lines = (os.environ.get("COMMIT_MSG") or "").strip().splitlines()
    first = lines[0] if lines else "（本機試跑）"
    # 合併 PR 的訊息是「Merge pull request #12 from 帳號/分支」，空一行後才是 PR 標題
    title = next((line for line in lines[1:] if line.strip()), "")
    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
    return {"sha": sha, "short": sha[:7], "time": now, "message": (title or first)[:60],
            "run_id": os.environ.get("GITHUB_RUN_ID", "")}


def run_demo():
    """真的執行一次系統，回傳 (對話紀錄, 統計表)。"""
    db = os.path.join(tempfile.mkdtemp(prefix="site_"), "demo.db")
    repository.init_db(db)
    for category, location, description in DEMO_ITEMS:
        repository.add_item(db, category, location, description)
    ask = ai_parser.make_keyword_ask()
    talks = []
    for text, name in DEMO:
        result = service.handle_message(db, text, name, ask)
        talks.append((text + (f"（姓名：{name}）" if name else ""), result["message"]))
    return talks, repository.category_stats(db)


def esc(text):
    return html.escape(str(text)).replace("\n", "<br>")


def build(out=OUT):
    info = version_info()
    talks, stats = run_demo()
    talk_rows = "\n".join(f"<tr><td>{esc(q)}</td><td>{esc(a)}</td></tr>" for q, a in talks)
    stat_rows = "\n".join(
        f"<tr><td>{esc(s['類別'])}</td><td>{s['總件數']}</td><td>{s['待認領']}</td><td>{s['已認領']}</td></tr>"
        for s in stats)
    with open(TEMPLATE, encoding="utf-8") as f:
        page = f.read()
    page = (page.replace("{{TALK_ROWS}}", talk_rows)
                .replace("{{STAT_ROWS}}", stat_rows)
                .replace("{{VERSION}}", esc(f"{info['short']}｜部署時間：{info['time']}｜{info['message']}")))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    with open(os.path.join(out, "deploy_info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    open(os.path.join(out, ".nojekyll"), "w").close()       # 告訴 GitHub Pages 不要再加工
    return info


if __name__ == "__main__":
    info = build()
    print("網站已產生在 _site/index.html，版本：", info["short"], info["message"])
