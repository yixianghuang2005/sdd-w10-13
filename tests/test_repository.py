"""0A 負責：資料存取層（repository.py）的測試。

上面兩個是老師的範例；請在「第一輪」「第二輪」下面加上你的測試。
提示：sample_db 裡有 1 號雨傘（圖書館）、2 號水壺（餐廳）、3 號雨傘（教室）。
"""
import pytest

import repository


# ---------------- 範例（老師提供）----------------
def test_add_item_returns_new_id(db):
    assert repository.add_item(db, "雨傘", "圖書館", "黑傘") == 1


def test_get_item_not_found_returns_none(db):
    assert repository.get_item(db, 99) is None


# ---------------- 第一輪：請從這裡開始加 ----------------
def test_get_item_returns_all_fields(sample_db):
    item = repository.get_item(sample_db, 2)
    assert item["id"] == 2
    assert item["category"] == "水壺"
    assert item["location"] == "餐廳"
    assert item["description"] == "藍色保溫瓶"
    assert item["status"] == "待認領"
    assert item["claimer"] is None


def test_find_items_by_category(sample_db):
    ids = [it["id"] for it in repository.find_items(sample_db, category="雨傘")]
    assert ids == [1, 3]


def test_mark_claimed_returns_true(sample_db):
    assert repository.mark_claimed(sample_db, 1, "王小明") is True


def test_mark_claimed_changes_status_and_claimer(sample_db):
    repository.mark_claimed(sample_db, 1, "王小明")
    item = repository.get_item(sample_db, 1)
    assert item["status"] == "已認領"
    assert item["claimer"] == "王小明"


def test_mark_claimed_does_not_touch_other_items(sample_db):
    repository.mark_claimed(sample_db, 1, "王小明")
    assert repository.get_item(sample_db, 3)["status"] == "待認領"


def test_add_item_ids_increase(db):
    assert repository.add_item(db, "雨傘", "圖書館", "黑傘") == 1
    assert repository.add_item(db, "水壺", "餐廳", "藍瓶") == 2


# ---------------- 第二輪：邊界與錯誤情況 ----------------
# 已認領的物品，查詢時不應該再出現
def test_find_items_excludes_claimed(sample_db):
    repository.mark_claimed(sample_db, 1, "王小明")
    ids = [it["id"] for it in repository.find_items(sample_db, category="雨傘")]
    assert ids == [3]


# 什麼條件都不給：列出全部待認領，依編號排序
def test_find_items_no_filter_returns_all_pending(sample_db):
    ids = [it["id"] for it in repository.find_items(sample_db)]
    assert ids == [1, 2, 3]


# 查詢結果的欄位內容要正確
def test_find_items_returns_category_and_location(sample_db):
    items = repository.find_items(sample_db, location="餐廳")
    assert items == [{"id": 2, "category": "水壺", "location": "餐廳"}]


# 同時給類別與地點，兩個條件都要符合
@pytest.mark.parametrize("category, location, expected_ids", [
    ("雨傘", "圖書館", [1]),
    ("雨傘", "教室", [3]),
    ("雨傘", "餐廳", []),
    ("水壺", "圖書館", []),
    (None, "教室", [3]),
    ("耳機", None, []),
])
def test_find_items_category_and_location(sample_db, category, location, expected_ids):
    ids = [it["id"] for it in repository.find_items(sample_db, category=category, location=location)]
    assert ids == expected_ids


# 同一件不能被標記兩次，第二次回傳 False，認領人不變
def test_mark_claimed_twice_fails(sample_db):
    assert repository.mark_claimed(sample_db, 1, "王小明") is True
    assert repository.mark_claimed(sample_db, 1, "李小華") is False
    assert repository.get_item(sample_db, 1)["claimer"] == "王小明"


# 標記不存在的編號，回傳 False
def test_mark_claimed_not_found_returns_false(sample_db):
    assert repository.mark_claimed(sample_db, 99, "王小明") is False


# count_claimed_by：認領過的人與沒認領過的人
def test_count_claimed_by(sample_db):
    repository.mark_claimed(sample_db, 1, "王小明")
    repository.mark_claimed(sample_db, 2, "王小明")
    repository.mark_claimed(sample_db, 3, "李小華")
    assert repository.count_claimed_by(sample_db, "王小明") == 2
    assert repository.count_claimed_by(sample_db, "李小華") == 1
    assert repository.count_claimed_by(sample_db, "陳大文") == 0


# 重複標記失敗時，不應該讓第二個人的認領數增加
def test_count_claimed_by_after_failed_claim(sample_db):
    repository.mark_claimed(sample_db, 1, "王小明")
    repository.mark_claimed(sample_db, 1, "李小華")
    assert repository.count_claimed_by(sample_db, "李小華") == 0


# 統計表：沒有物品的類別（鑰匙）也要列出，件數都是 0
def test_category_stats_lists_empty_category(sample_db):
    rows = {r["類別"]: r for r in repository.category_stats(sample_db)}
    assert "鑰匙" in rows
    assert rows["鑰匙"]["總件數"] == 0
    assert rows["鑰匙"]["待認領"] == 0
    assert rows["鑰匙"]["已認領"] == 0


# 空資料庫的統計表也要依序列出全部類別
def test_category_stats_empty_db_lists_all_categories(db):
    from config import CATEGORIES
    rows = repository.category_stats(db)
    assert [r["類別"] for r in rows] == CATEGORIES


# 統計表：雨傘 2 件，認領 1 件後，待認領 1、已認領 1
def test_category_stats_counts_after_claim(sample_db):
    repository.mark_claimed(sample_db, 1, "王小明")
    rows = {r["類別"]: r for r in repository.category_stats(sample_db)}
    assert rows["雨傘"] == {"類別": "雨傘", "總件數": 2, "待認領": 1, "已認領": 1}
    assert rows["水壺"] == {"類別": "水壺", "總件數": 1, "待認領": 1, "已認領": 0}


# init_db 會清掉舊資料
def test_init_db_resets_items(sample_db):
    repository.init_db(sample_db)
    assert repository.get_item(sample_db, 1) is None
    assert repository.find_items(sample_db) == []


# ---------------- W12 第一輪 ----------------
def test_w12_category_stats_after_claim(sample_db):
    repository.mark_claimed(sample_db, 1, "小明")
    stats = {s["類別"]: s for s in repository.category_stats(sample_db)}
    assert stats["雨傘"]["總件數"] == 2
    assert stats["雨傘"]["已認領"] == 1
    assert stats["雨傘"]["待認領"] == 1


# ---------------- W12 第二輪 ----------------
@pytest.mark.parametrize("location, expected_ids", [
    ("圖書館", [1]),
    ("教室", [3]),
    ("操場", []),
])
def test_w12_find_items_by_location(sample_db, location, expected_ids):
    items = repository.find_items(sample_db, None, location)
    assert [it["id"] for it in items] == expected_ids


# ---------------- W14 第一輪 ----------------
def test_w14_stats_has_raincoat(sample_db):
    names = [s["類別"] for s in repository.category_stats(sample_db)]
    assert "雨衣" in names
