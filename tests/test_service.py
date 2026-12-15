"""0B 負責：商業規則層（service.py）的測試。

上面兩個是老師的範例；請在「第一輪」「第二輪」下面加上你的測試。
提示：service 的每個函式都回傳 {"ok": ..., "message": ..., "data": ...}，大多只要檢查 ["ok"]。
"""
import pytest

import service


# ---------------- 範例（老師提供）----------------
def test_report_found_normal(db):
    assert service.report_found(db, "雨傘", "圖書館")["ok"] is True


@pytest.mark.parametrize("item_id, claimer, expected_ok", [
    (1, "王小明", True),      # 正常：認領 1 號
    (99, "王小明", False),    # 錯誤：沒有 99 號
])
def test_claim(sample_db, item_id, claimer, expected_ok):
    assert service.claim(sample_db, item_id, claimer)["ok"] is expected_ok


# ---------------- 第一輪：請從這裡開始加 ----------------

@pytest.mark.parametrize("category, location, expected_ok", [
    ("雨傘", "圖書館", True),   # 正常
    ("飛機", "圖書館", False),  # 類別不在清單
    ("雨傘", None, False),      # 沒有地點
    ("雨傘", "月球", False),    # 地點不在清單
])
def test_report_found_cases(db, category, location, expected_ok):
    assert service.report_found(db, category, location)["ok"] is expected_ok


def test_claim_without_id_fails(sample_db):
    assert service.claim(sample_db, None, "王小明")["ok"] is False


def test_search_umbrella_finds_two(sample_db):
    result = service.search(sample_db, "雨傘", None)
    assert len(result["data"]["items"]) == 2

# ---------------- 第二輪：邊界與錯誤情況 ----------------

# 同一個人認領第 3 件要失敗（每人上限 2 件）
def test_third_claim_by_same_person_fails(sample_db):
    assert service.claim(sample_db, 1, "王小明")["ok"] is True
    assert service.claim(sample_db, 2, "王小明")["ok"] is True
    assert service.claim(sample_db, 3, "王小明")["ok"] is False


# 上限是「每人」的：王小明認領滿 2 件後，李小華還是可以認領
def test_claim_limit_is_per_person(sample_db):
    service.claim(sample_db, 1, "王小明")
    service.claim(sample_db, 2, "王小明")
    assert service.claim(sample_db, 3, "李小華")["ok"] is True


# 描述剛好 50 字可以登記，51 字、100 字要拒絕
@pytest.mark.parametrize("length, expected_ok", [
    (50, True),
    (51, False),
    (100, False),
])
def test_description_length_limit(db, length, expected_ok):
    result = service.report_found(db, "雨傘", "圖書館", "藍" * length)
    assert result["ok"] is expected_ok


# 認領人姓名是空字串、只有空白、None 都要失敗
@pytest.mark.parametrize("claimer", ["", "   ", None])
def test_claim_blank_name_fails(sample_db, claimer):
    assert service.claim(sample_db, 1, claimer)["ok"] is False


# 已經被認領的物品，不能再被別人認領
def test_claim_already_claimed_fails(sample_db):
    assert service.claim(sample_db, 1, "王小明")["ok"] is True
    assert service.claim(sample_db, 1, "李小華")["ok"] is False


# 什麼條件都不給就查詢，要失敗
def test_search_without_conditions_fails(sample_db):
    assert service.search(sample_db, None, None)["ok"] is False


# 已被認領的物品不會再出現在查詢結果裡
def test_search_excludes_claimed_items(sample_db):
    service.claim(sample_db, 1, "王小明")
    result = service.search(sample_db, "雨傘", None)
    ids = [it["id"] for it in result["data"]["items"]]
    assert ids == [3]


# AI 只回地點時（類別未知），也要找得到 2 號（餐廳的水壺）
def test_search_by_location_only_via_ai(sample_db, fake_ai):
    ask = fake_ai({"有人在餐廳撿到東西嗎": "查詢|未知|餐廳"})
    result = service.handle_message(sample_db, "有人在餐廳撿到東西嗎", "", ask)
    ids = [it["id"] for it in result["data"]["items"]]
    assert 2 in ids
    
# ---------------- W12 第一輪 ----------------
def test_w12_count_waiting(sample_db):
    assert service.count_waiting(sample_db) == 3

# ---------------- W12 第二輪 ----------------
@pytest.mark.parametrize("claim_ids, expected", [
    ([], 3),
    ([1], 2),
    ([1, 2], 1),
])
def test_w12_count_waiting_after_claims(sample_db, claim_ids, expected):
    for item_id in claim_ids:
        service.claim(sample_db, item_id, "小明")
    assert service.count_waiting(sample_db) == expected

# ---------------- W14 第一輪 ----------------
def test_w14_report_message_has_office_hours(db):
    result = service.report_found(db, "雨傘", "圖書館")
    assert result["ok"] is True
    assert "9:00" in result["message"]