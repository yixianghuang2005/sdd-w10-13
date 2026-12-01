import pytest
import repository
import service
"""0D（加分題 A）：整合測試。從「一句話」經過假 AI，一路測到資料庫。

上面是老師的範例；請加上你的測試。
"""


# ---------------- 範例（老師提供）----------------
def test_register_by_sentence(db, fake_ai):
    ask = fake_ai({"我在餐廳撿到一張學生證": "登記|學生證|餐廳"})
    result = service.handle_message(db, "我在餐廳撿到一張學生證", "", ask)
    assert result["ok"] is True


# ---------------- 請從這裡開始加 ----------------
# 一句話登記後，再用一句話查詢，找得到剛登記的東西
def test_register_then_search_finds_item(db, fake_ai):
    ask = fake_ai({
        "我在餐廳撿到一張學生證": "登記|學生證|餐廳",
        "有人撿到學生證嗎": "查詢|學生證|餐廳",
    })
    assert service.handle_message(db, "我在餐廳撿到一張學生證", "", ask)["ok"] is True
    result = service.handle_message(db, "有人撿到學生證嗎", "", ask)
    assert result["ok"] is True
    assert len(result["data"]["items"]) == 1


# 一句話登記後，資料庫裡真的有這筆（類別、地點、狀態都對）
def test_register_writes_to_database(db, fake_ai):
    ask = fake_ai({"我在教室撿到一把鑰匙": "登記|鑰匙|教室"})
    result = service.handle_message(db, "我在教室撿到一把鑰匙", "", ask)
    item = repository.get_item(db, result["data"]["id"])
    assert item["category"] == "鑰匙"
    assert item["location"] == "教室"
    assert item["status"] == "待認領"


# 用一句話認領 2 號成功，資料庫變成已認領；另一個人用同一句話認領就失敗
def test_claim_by_sentence_then_second_person_fails(sample_db, fake_ai):
    ask = fake_ai({"我要認領 2 號": "認領|未知|未知"})
    first = service.handle_message(sample_db, "我要認領 2 號", "王小明", ask)
    second = service.handle_message(sample_db, "我要認領 2 號", "李小華", ask)
    assert first["ok"] is True
    assert second["ok"] is False
    item = repository.get_item(sample_db, 2)
    assert item["status"] == "已認領"
    assert item["claimer"] == "王小明"


# 與系統無關的話，不應該改動資料庫
def test_unrelated_message_does_not_change_db(sample_db, fake_ai):
    ask = fake_ai({"幫我推薦晚餐": "其他|未知|未知"})
    result = service.handle_message(sample_db, "幫我推薦晚餐", "", ask)
    assert result["ok"] is False
    assert len(repository.find_items(sample_db)) == 3


# AI 沒有回覆（假 AI 的表上沒有這句話）
def test_ai_no_reply_fails(sample_db, fake_ai):
    ask = fake_ai({})
    result = service.handle_message(sample_db, "我撿到東西", "", ask)
    assert result["ok"] is False


# 使用者什麼都沒打（空字串或只有空白）
@pytest.mark.parametrize("text", ["", "   "])
def test_blank_message_fails(sample_db, fake_ai, text):
    ask = fake_ai({})
    assert service.handle_message(sample_db, text, "", ask)["ok"] is False