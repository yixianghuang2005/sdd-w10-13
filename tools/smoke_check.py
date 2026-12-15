"""W14 加分 B：上線後的檢查（老師提供，請勿修改）。

「部署成功」只代表 GitHub 收下了檔案，不代表大家打開網站看到的已經是新版本。
這支程式每 15 秒去讀一次線上網站的 deploy_info.json，最多等 5 分鐘：
  線上版本 = 這次的 commit → 成功（結束碼 0）
  一直不是                  → 失敗（結束碼 1，CI 亮紅燈）
需要兩個環境變數：SITE_URL（網站網址，由 deploy 工作提供）、COMMIT_SHA。
"""
import json
import os
import sys
import time
import urllib.request


def fetch_info(site_url):
    url = site_url.rstrip("/") + "/deploy_info.json?t=" + str(int(time.time()))   # 加時間避免讀到快取
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def wait_for_version(site_url, sha, timeout=300, interval=15, fetch=fetch_info, sleep=time.sleep):
    waited = 0
    while waited <= timeout:
        try:
            info = fetch(site_url)
            live = info.get("sha", "")
            print(f"{waited:>4} 秒：線上版本 {live[:7]}")
            if live == sha:
                return True
        except Exception as e:
            print(f"{waited:>4} 秒：還讀不到網站（{type(e).__name__}）")
        sleep(interval)
        waited += interval
    print("等了", timeout, "秒，線上版本還不是", sha[:7])
    return False


def main():
    site = os.environ.get("SITE_URL", "").strip()
    sha = os.environ.get("COMMIT_SHA", "").strip()
    if not site or not sha:
        print("缺少 SITE_URL 或 COMMIT_SHA。cd.yml 的 smoke 工作有照手冊加上 env 嗎？")
        sys.exit(1)
    ok = wait_for_version(site, sha)
    print("上線檢查：" + ("通過，大家看到的已經是新版本" if ok else "失敗"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
