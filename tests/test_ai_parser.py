"""0C 負責：AI 解讀層（ai_parser.py）的測試。

這一層不呼叫真的 AI：直接把「AI 可能的回覆」交給 parse_reply()，檢查整理出來的欄位。
上面兩個是老師的範例；請在「第一輪」「第二輪」下面加上你的測試。
"""
import pytest

import ai_parser


# ---------------- 範例（老師提供）----------------
def test_parse_standard_reply():
    result = ai_parser.parse_reply("登記|雨傘|圖書館", "我在圖書館撿到一把傘")
    assert result["action"] == "登記"
    assert result["category"] == "雨傘"


@pytest.mark.parametrize("reply, user_text, field, expected", [
    ("", "隨便說說", "action", "未知"),          # AI 沒回覆
])
def test_parse_reply_fields(reply, user_text, field, expected):
    assert ai_parser.parse_reply(reply, user_text)[field] == expected


# ---------------- 第一輪：請從這裡開始加 ----------------
@pytest.mark.parametrize("reply, user_text, field, expected", [
    # 1. AI 回覆包含特殊符號
    ("【登記】|【雨傘】|圖書館。", "我撿到雨傘", "action", "登記"),

    # 2. 從使用者原話取得編號
    ("認領|未知|未知", "我要認領 3 號", "item_id", 3),

    # 3. 正常類別辨識
    ("查詢|耳機|教室", "我在找耳機", "category", "耳機"),

    # 4. 不存在的地點
    ("查詢|耳機|月球", "我在找耳機", "location", "未知"),

    # 5. 正常地點辨識
    ("登記|水壺|餐廳", "我撿到水壺", "location", "餐廳"),

    # 6. 不存在的動作
    ("刪除|雨傘|圖書館", "刪除雨傘", "action", "未知"),

    # 7. 不存在的類別
    ("查詢|飛機|教室", "我要找飛機", "category", "未知"),

    # 8. 使用者沒有提供編號
    ("認領|未知|未知", "我要認領物品", "item_id", None),
])
def test_round1_parse_reply(reply, user_text, field, expected):
    result = ai_parser.parse_reply(reply, user_text)
    assert result[field] == expected

# ---------------- 第二輪：邊界與錯誤情況 ----------------
@pytest.mark.parametrize("reply, user_text, field, expected", [
    # 1. 多個類別，取最早出現的水壺（P-A2）
    ("查詢|水壺雨傘|教室", "我要找水壺", "category", "水壺"),

    # 2. 多個類別，取最早出現的雨傘（P-A2）
    ("查詢|雨傘水壺|教室", "我要找雨傘", "category", "雨傘"),

    # 3. 兩位數物品編號
    ("認領|未知|未知", "認領 12 號", "item_id", 12),

    # 4. 國字物品編號
    ("認領|未知|未知", "認領三號", "item_id", None),

    # 5. AI 回覆缺少地點欄位
    ("查詢|耳機", "我要找耳機", "location", "未知"),
])
def test_round2_parse_reply(reply, user_text, field, expected):
    result = ai_parser.parse_reply(reply, user_text)
    assert result[field] == expected


# 6. AI 完全沒有回覆
def test_round2_empty_reply():
    result = ai_parser.parse_reply("", "隨便說說")
    assert result == {
        "action": "未知",
        "category": "未知",
        "location": "未知",
        "item_id": None
    }


@pytest.mark.parametrize("user_text, expected_action", [
    # 7. 詢問是否有人撿到物品，應判斷為查詢
    ("有人撿到學生證嗎", "查詢"),

    # 8. 使用者撿到物品，應判斷為登記
    ("我在操場撿到一個水壺", "登記"),
])
def test_round2_keyword_ask(user_text, expected_action):
    ask = ai_parser.make_keyword_ask()
    result = ai_parser.parse_message(user_text, ask)
    assert result["action"] == expected_action

# ---------------- W12 第一輪 ----------------
@pytest.mark.parametrize("text, expected", [
    ("我要認領３號", "我要認領3號"),
    ("認領１２號", "認領12號"),
    ("沒有數字", "沒有數字"),
])
def test_w12_to_halfwidth_digits(text, expected):
    assert ai_parser.to_halfwidth_digits(text) == expected

# ---------------- W12 第二輪 ----------------
@pytest.mark.parametrize("text, expected", [
    ("０", "0"),
    ("２０２６年", "2026年"),
    ("abc", "abc"),
])
def test_w12_to_halfwidth_more(text, expected):
    assert ai_parser.to_halfwidth_digits(text) == expected


# ---------------- W14 第一輪 ----------------
@pytest.mark.parametrize("text, expected", [
    ("我在圖書館撿到一把傘", "登記|雨傘|圖書館"),
    ("有人撿到學生卡嗎", "查詢|學生證|未知"),
    ("我在餐廳撿到一把雨傘", "登記|雨傘|餐廳"),
])
def test_w14_keyword_alias(text, expected):
    assert ai_parser.make_keyword_ask()(text) == expected