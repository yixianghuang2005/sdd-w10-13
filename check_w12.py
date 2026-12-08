"""W12 進度自我檢查（老師提供，請勿修改）。
用法：在 repo 資料夾的終端機輸入  python check_w12.py

它會先執行 git fetch 取得 GitHub 上的最新狀態，再把 GitHub 上的 main 另外取出一份，
照 CI 的步驟（run_checks.py、pytest）跑一次，預測 GitHub 上會不會是綠燈。不會修改任何檔案。

注意：紅燈、綠燈的「正式結果」以 GitHub 上 PR 頁面與 Actions 分頁為準；
Ruleset 有沒有設好，這支程式看不到，請組長到 GitHub 的 Settings → Rules 確認。"""
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
try:
    sys.stdout.reconfigure(errors="replace")
except Exception:
    pass

CI_FILE = ".github/workflows/ci.yml"
ROUND1 = ["c1-0A", "c1-0B", "c1-0C"]
ROUND2 = ["c2-0A", "c2-0B", "c2-0C"]


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def export(ref, folder):
    """把 GitHub 上某個版本的檔案取出到 folder（不動到你的工作資料夾）。"""
    r = subprocess.run(["git", "archive", "--format=zip", ref], capture_output=True)
    if r.returncode != 0:
        return False
    zipfile.ZipFile(io.BytesIO(r.stdout)).extractall(folder)
    return True


def run_at(folder, *cmd):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, *cmd], cwd=folder, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    return r.returncode, r.stdout + r.stderr


def tag_on_main(tag):
    return (git("rev-parse", "--verify", f"refs/tags/{tag}")[0] == 0
            and git("merge-base", "--is-ancestor", tag, "origin/main")[0] == 0)


def read(folder, path):
    try:
        with open(os.path.join(folder, path), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


code, _ = git("fetch", "origin", "--prune", "--tags", "--force", "--quiet")
if code != 0:
    print("無法連到 GitHub（git fetch 失敗）。請確認網路與登入狀態後再試。")
    sys.exit(1)

# 從 main 的合併紀錄找出合併過的 PR，並數每個 PR 有幾個 commit
_, merges = git("log", "origin/main", "--merges", "--format=%H %s")
merged, n_commits = set(), {}
for line in merges.splitlines():
    sha, _, subject = line.partition(" ")
    m = re.match(r"Merge pull request #\d+ from [^/]+/(\S+)", subject)
    if m:
        branch = m.group(1)
        merged.add(branch)
        _, n = git("rev-list", "--count", f"{sha}^1..{sha}^2")
        n_commits[branch] = max(n_commits.get(branch, 0), int(n or 0))

work = tempfile.mkdtemp(prefix="w12_check_")
try:
    main_dir = os.path.join(work, "main")
    export("origin/main", main_dir)
    has_ci = os.path.exists(os.path.join(main_dir, CI_FILE))
    checks_ok = run_at(main_dir, "run_checks.py")[0] == 0
    code, out = run_at(main_dir, "-m", "pytest", "-q")
    pytest_ok = code == 0

    r1 = [b for b in ROUND1 if b in merged]
    r1_two = [b for b in r1 if n_commits.get(b, 0) >= 2]
    r2 = [b for b in ROUND2 if b in merged]

    items = [
        ("CI 設定已合併（main 上有 .github/workflows/ci.yml）", has_ci),
        (f"第一輪已合併的 PR：{', '.join(r1) or '（無）'}（需要 c1-0A、c1-0B、c1-0C）", len(r1) == 3),
        (f"第一輪的 PR 都有「先紅後綠」的兩個以上 commit：{', '.join(r1_two) or '（無）'}", len(r1_two) == 3),
        (f"第二輪已合併的 PR：{', '.join(r2) or '（無）'}（需要 c2-0A、c2-0B、c2-0C）", len(r2) == 3),
        ("照 CI 步驟在本機重跑 GitHub 上的 main：run_checks.py 通過", checks_ok),
        ("照 CI 步驟在本機重跑 GitHub 上的 main：pytest 全過", pytest_ok),
        ("已建立 tag w12，且在 main 上", tag_on_main("w12")),
    ]
    print("=========== W12 進度檢查（看的是 GitHub 上的 main）===========")
    for text, ok in items:
        print(("[完成] " if ok else "[未完成] ") + text)
    print("[自己確認] Ruleset 有要求 test 通過：GitHub → Settings → Rules → Rulesets（這支程式看不到）")
    print("[自己確認] 第一輪每個 PR 都真的出現過紅燈：打開 PR 頁面，看 commit 旁邊的紅色叉叉")

    ci_text = read(main_dir, CI_FILE)
    readme = read(main_dir, "README.md")
    bonus_a = "actions/workflows/ci.yml/badge.svg" in readme and "compat:" in ci_text
    bonus_b = "mutation_check.py --strict" in ci_text
    if "badge.svg" in readme or "compat" in ci_text or "mutation_check" in ci_text:
        print("\n----------- 加分題 -----------")
        print(("[完成] " if bonus_a else "[未完成] ")
              + f"加分 A：README 徽章 {'有' if 'badge.svg' in readme else '沒有'}，"
              f"ci.yml 的 compat 工作 {'有' if 'compat:' in ci_text else '沒有'}")
        print(("[完成] " if bonus_b else "[未完成] ")
              + f"加分 B：ci.yml {'有' if bonus_b else '沒有'} mutation_check.py --strict")
        if bonus_b:
            code_m, _ = run_at(main_dir, "mutation_check.py", "--strict")
            print("        本機重跑 mutation_check --strict：" + ("全部抓到" if code_m == 0 else "還有沒抓到的（CI 會紅燈）"))

    if not checks_ok:
        print("\nrun_checks.py 沒通過：在自己電腦 git switch main、git pull 後執行 python run_checks.py 看原因。")
    if not pytest_ok:
        print("\npytest 沒有全過，最後幾行：")
        print("\n".join(out.strip().splitlines()[-8:]))
    odd = sorted(b for b in merged if re.match(r"c\d", b) and not re.match(r"c[12]-0[ABCD]$", b))
    if odd:
        print("\n注意：這些 PR 的分支名稱不符合規則（應為 c1-0A、c2-0B 這種格式）：", ", ".join(odd))
finally:
    shutil.rmtree(work, ignore_errors=True)
