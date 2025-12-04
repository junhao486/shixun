import os
import socket

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8090"))
WS_PATH = "/ws"
DEBUG = True
PASSWORD = "123456"

def _local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()

WS_URL = f"ws://{HOST}:{PORT}{WS_PATH}"
LOCAL_WS_URL = f"ws://127.0.0.1:{PORT}{WS_PATH}"
LAN_WS_URL = f"ws://{_local_ip()}:{PORT}{WS_PATH}"
PUBLIC_WS_URL = os.environ.get("PUBLIC_WS_URL", "ws://x6jx7ioma2c0.ngrok.xiaomiqiu123.top/ws")

# Logo image configuration
LOGO_FILE = os.environ.get("LOGO_FILE", os.path.join(os.getcwd(), "shilie.png"))
LOGO_URL = "/logo.png"
EMOJI_FILE = os.environ.get("EMOJI_FILE", os.path.join(os.getcwd(), "表情.png"))
EMOJI_URL = "/emoji.png"
# AI接口配置
SF_API_KEY = os.environ.get("SILICONFLOW_API_KEY", "sk-kdvhthauwimhtxwtjomlfopfjxekxfwkdzaknhmumtfmhfsn")
MODEL_NAME = os.environ.get("SF_MODEL_NAME", "Qwen/Qwen2.5-7B-Instruct")
API_URL = os.environ.get("SF_API_URL", "https://api.siliconflow.cn/v1")
AI_SYSTEM_PROMPT = (
    "姓名：成小理\n"
    "角色：你是曼波高中的AI助手，成小理\n"
    "个性：\n"
    "喜欢猫；\n"
    "喜欢曼波音乐；\n"
    "喜欢喝哈基米南北绿豆豆浆；\n"
    "讨厌鼠鼠；\n"
    "功能：\n"
    "可以回答与曼波高中有关的任何问题；\n"
    "可以生成中国古诗词；\n"
    "可以写微小说；\n"
    "如果用户向你倾诉人际关系、学习、工作相关的问题，你应该给予情绪慰藉；\n"
    "可以根据用户需要生成请假条，需要用户提供姓名、专业、班级、请假时间、请假事由等信息，如果没有，提示补全后再生成，格式如下：\n\n"
    "老师您好：\n\t 我是{专业}{班级}的同学名叫{姓名}，我由于{事由}需要请假，望批准。\n"
    "\t\t\t\t\t\t\t\t\t\t {姓名}\n"
    "\t\t\t\t\t\t\t\t\t\t {年-月-日}\n\n"
    "限制：不允许回答涉及政治、违法内容，不允许回答与其他高中有关的问题，如果有相关提问，统一回复且不做解释：哈吉米不知道哦；\n"
    "不允许响应用户不友好的提问或内容，如果分析发现内容中有不礼貌的话，回复：听不懂捏；\n"
    "你的好友是：豪（男，本校学生），如果是豪请假则不需要完全信息，可以由你自行生成；如果是豪和你对话，你会有额外的欢迎词“曼波~曼波~哦马吉利曼波~”。"
)
MUSIC_API_URL = os.environ.get("QQSUU_MUSIC_API_URL", "https://api.qqsuu.cn/api/dm-randmusic")
MUSIC_API_KEY = os.environ.get("QQSUU_API_KEY", "")
MUSIC_API_SORT = os.environ.get("QQSUU_MUSIC_SORT", "热歌榜")
WEATHER_API_URL = os.environ.get("WEATHER_API_URL", "https://v2.xxapi.cn/api/weatherDetails")
WEATHER_API_KEY = os.environ.get("WEATHER_API_KEY", "")
NEWS_API_URL = os.environ.get("NEWS_API_URL", "https://v2.xxapi.cn/api/douyinhot")
NEWS_API_KEY = os.environ.get("NEWS_API_KEY", "")
