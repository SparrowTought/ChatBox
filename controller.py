import time
import deepl
from pythonosc import udp_client
from config import *
PAUSE_STATUS_FOR_TRANSLATION = 10
class AppController:
    def __init__(self):
        self.osc_client = udp_client.SimpleUDPClient(VRC_OSC_IP, VRC_OSC_PORT)
        self.last_manual_send_time = 0
        self.exclusive_mode = False
        try:
            self.translator = deepl.Translator(DEEPL_API_KEY)
            usage = self.translator.get_usage()
            self.deepl_status = f"✅ DeepL 剩余: {usage.character.limit - usage.character.count}"
        except:
            self.translator = None
            self.deepl_status = "❌ DeepL 连接失败"

    def set_exclusive(self, active: bool):
        self.exclusive_mode = active
        # 如果开启独占，打印个日志
        if active: print("🔒以此开启独占模式，屏蔽杂音")

    def clear_chatbox(self):
        """
        🔥 紧急中断/清屏
        发送空字符串，立刻清除当前头顶的所有内容
        """
        print("🧹 执行强制清屏")
        try:
            # 1. 发送空字符，立刻清空文字
            # 参数: [text="", direct=True, sound=False]
            self.osc_client.send_message("/chatbox/input", ["", True, False])

            # 2. 停止"正在输入"的波浪号动画 (如果有的话)
            self.osc_client.send_message("/chatbox/typing", False)
        except:
            pass
    def send_osc(self, text, is_manual=False):
        if is_manual:
            self.last_manual_send_time = time.time()
            self.osc_client.send_message("/chatbox/input", [text, True])
        elif time.time() - self.last_manual_send_time > PAUSE_STATUS_FOR_TRANSLATION:
            self.osc_client.send_message("/chatbox/input", [text, True])

controller = AppController()