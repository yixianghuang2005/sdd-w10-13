"""W14 進度自我檢查（老師提供，請勿修改）。
用法：在 repo 資料夾的終端機輸入  python check_w14.py

它會 git fetch 取得 GitHub 上的最新狀態，檢查 PR 與標籤，
再打開你們的 GitHub Pages 網站，看看線上版本是不是 main 的最新版本。不會修改任何檔案。"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
try:
    sys.stdout.reconfigure(errors="replace")
except Exception:
    pass

ROUND1 = ["d1-0A", "d1-0B", "d1-0C"]
KIT = [".github/workflows/cd.yml", "tools/build_site.py", "site/template.html"]


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def site_url():
    """從 origin 的網址推出 GitHub Pages 的網址：https://帳號.github.io/repo名稱/"""
    if os.environ.get("SITE_URL"):
        return os.environ["SITE_URL"]
    _, url = git("remote", "get-url", "origin")
    m = re.search(r"github\.com[/:]([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    return f"https://{m.group(1).lower()}.github.io/{m.group(2)}/" if m else ""


def get_json(url):
    try:
        with urllib.request.urlopen(url + "?t=" + str(int(time.time())), timeout=15) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


code, _ = git("fetch", "origin", "--prune", "--tags", "--force", "--quiet")
if code != 0:
    print("無法連到 GitHub（git fetch 失敗）。請確認網路與登入狀態後再試。")
    sys.exit(1)

_, merges = git("log", "origin/main", "--merges", "--format=%H %s")
merged = []                                       # 由舊到新
for line in reversed(merges.splitlines()):
    sha, _, subject = line.partition(" ")
    m = re.match(r"Merge pull request #\d+ from [^/]+/(\S+)", subject)
    if m:
        merged.append(m.group(1))

has_kit = all(git("cat-file", "-e", f"origin/main:{p}")[0] == 0 for p in KIT)
r1 = [b for b in ROUND1 if b in merged]
bad = "d2-0B" in merged
revert = bad and any(b.startswith("revert-") and "d2-0B" in b for b in merged[merged.index("d2-0B") + 1:])
tag_ok = (git("rev-parse", "--verify", "refs/tags/w14")[0] == 0
          and git("merge-base", "--is-ancestor", "w14", "origin/main")[0] == 0)
_, main_sha = git("rev-parse", "origin/main")

items = [
    ("CD 套件已合併（cd.yml、tools/build_site.py、site/template.html）", has_kit),
    (f"第一輪已合併的 PR：{', '.join(r1) or '（無）'}（需要 d1-0A、d1-0B、d1-0C）", len(r1) == 3),
    ("第二輪：d2-0B 已合併", bad),
    ("第二輪：d2-0B 之後有合併 Revert 的 PR（分支名稱 revert-…-d2-0B）", revert),
    ("已建立 tag w14，且在 main 上", tag_ok),
]
print("=========== W14 進度檢查（看的是 GitHub 上的 main）===========")
for text, ok in items:
    print(("[完成] " if ok else "[未完成] ") + text)

url = site_url()
print("\n----------- 線上網站：" + (url or "（無法從 origin 推出網址）") + " -----------")
info = get_json(url + "deploy_info.json") if url else None
if info:
    same = info.get("sha") == main_sha
    print(("[完成] " if same else "[未完成] ")
          + f"線上版本 {info.get('short')}（{info.get('time')}）"
          + ("就是 main 的最新版本" if same else f"，main 最新是 {main_sha[:7]}：等 CD 跑完，或到 Actions 看部署有沒有失敗"))
else:
    print("[未完成] 讀不到線上網站：Settings → Pages 的 Source 選 GitHub Actions 了嗎？第一次部署成功了嗎？")
print("[自己確認] repo 首頁右側 Deployments 有 github-pages；Actions 裡 CD 的 test、build、deploy 都是綠勾")
