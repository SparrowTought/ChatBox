# config.py

DEEPL_API_KEY = "733bf8d3-3618-45d7-b9b5-473373ad7315:fx"
VRC_OSC_IP = "127.0.0.1"
VRC_OSC_PORT = 9000
deepseek_api_key = "sk-5ab40caf25f94327be03b80c062340ad"
weather_key = "70fc4a920db1456c9b20fc5d127de2a5"
# 默认网易云路径
DEFAULT_NCM_PATH = r""

# 🔥 全局配置字典 (UI会修改这里，Worker会读取这里

LANG_MAP = {"英语": "EN-US", "日语": "JA", "韩语": "KO", "西班牙语": "ES", "德语": "DE", "俄语": "RU"}

APP_CONFIG = {
    "ncm_path": DEFAULT_NCM_PATH,
    "show_lyrics": False,
    "show_music": True,
    "show_time_hp": True,
    "show_process": True,
    "show_hardware": True,
    "show_weather": True,    # 🔥 新增：天气开关
    "refresh_interval": 3,
    "enable_ai_reply": False,
    "tts_voice": "晓晓 (知性女声 - 推荐)",
    "time_hp_color": ""
}
AUTO_TTS_MAP = {
    "英语": "🇺🇸 英语 - 安娜 (Ana)",
    "日语": "🇯🇵 日语 - 七海 (Nanami)",
    "韩语": "🇰🇷 韩语 - 善希 (SunHi)",
    "西班牙语": "🇪🇸 西语 - 埃尔维拉 (Elvira)",
    "德语": "🇩🇪 德语 - 卡特佳 (Katja)",
    "俄语": "🇷🇺 俄语 - 斯韦特兰娜 (Svetlana)",
    "法语": "🇫🇷 法语 - 丹妮丝 (Denise)"
}