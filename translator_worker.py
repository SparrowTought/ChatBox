import time
import threading
import psutil
import uiautomation as auto
import comtypes
from config import LANG_MAP
from controller import controller
from openai import OpenAI


class TranslatorWorker:
    def __init__(self, log_callback):
        self.running = False
        self.log = log_callback
        self.caption_pid = None

        # --- 核心变量：用于断句逻辑 ---
        self.last_segment = ""  # 上一次读取到的原始文本
        self.last_translated_text = ""  # 上一次翻译成功的文本 (防止重复发)
        self.last_update_time = time.time()  # 上一次文本变动的时间
        self.silence_threshold = 1.5  # 🔥 静音阈值：1.5秒没说话就视为一句结束

        # DeepSeek 配置
        self.api_key = "sk-5ab40caf25f94327be03b80c062340ad"
        self.base_url = "https://api.deepseek.com"

        self.client = None
        try:
            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
            self.log("✅ DeepSeek 断句翻译模式已就绪")
        except Exception as e:
            self.log(f"❌ DeepSeek 连接失败: {e}")

        # 语言映射
        self.lang_map = LANG_MAP.copy() if LANG_MAP else {
            "中文": "Simplified Chinese",
            "英语": "English",
            "日语": "Japanese"
        }

    # --- DeepSeek 翻译接口 (保持不变) ---
    def translate_text(self, text, target_lang_name):
        if not self.client: return "API未连接", "Error"

        target_lang = self.lang_map.get(target_lang_name, "Simplified Chinese")

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system",
                     "content": f"You are a translator. Translate into {target_lang}. Output ONLY the translation."},
                    {"role": "user", "content": text}
                ],
                temperature=1.3,
                stream=False
            )
            return response.choices[0].message.content.strip(), "DeepSeek"
        except Exception as e:
            return f"DS错误: {e}", "Error"

    # --- 发送逻辑 ---
    def send_translation(self, text):
        if not text: return

        def _task():
            # 记录这次翻译的内容，防止重复
            self.last_translated_text = text

            # self.log(f"🤔 正在翻译: {text}")
            trans_result, source = self.translate_text(text, "中文")

            if source != "Error":
                output = f"{trans_result}"
                self.log(f"🤖 译文: {output}")

            else:
                self.log(f"⚠️ {trans_result}")

        threading.Thread(target=_task, daemon=True).start()

    # --- Win11 字幕监听 (核心修改部分) ---
    def run_listener(self):
        comtypes.CoInitialize()
        self.running = True

        # 1. 启动/寻找字幕进程
        self.caption_pid = self.ensure_live_captions()
        if not self.caption_pid:
            self.log("❌ 未找到 LiveCaptions，请手动开启")
            return

        try:
            window = auto.WindowControl(searchDepth=1, ProcessId=self.caption_pid,
                                        ClassName="LiveCaptionsDesktopWindow")
            self.log(">>> 🔴 智能断句监听模式已启动")
            self.log(f">>> 说明：每句话说完(停顿{self.silence_threshold}秒)或出现标点时才会翻译")

            while self.running:
                text_el = window.TextControl(searchDepth=10, AutomationId="CaptionsTextBlock")

                if text_el.Exists(0, 0):
                    full_text = text_el.Name
                    if full_text:
                        # Win11字幕是多行的，我们只取最后一行（最新的一句）
                        lines = [l.strip() for l in full_text.split('\n') if l.strip()]
                        if not lines:
                            time.sleep(0.1)
                            continue

                        current_active_text = lines[-1]

                        # --- 🔥 智能断句核心逻辑 Start ---

                        # 1. 检测文本是否发生了变化
                        if current_active_text != self.last_segment:
                            self.last_segment = current_active_text
                            self.last_update_time = time.time()  # 重置计时器

                        # 2. 计算静音时长
                        time_since_update = time.time() - self.last_update_time

                        # 3. 判断条件 A: 是否包含结束标点
                        # Win11 有时候会自动加标点，检测到标点说明一句话结束了
                        ends_with_punc = current_active_text.endswith(('.', '?', '!', '。', '？', '！', '…'))

                        # 4. 判断条件 B: 静音超时 (比如说话人停顿了 1.5秒)
                        is_timeout = (time_since_update > self.silence_threshold)

                        # 5. 触发翻译
                        # 条件：(有标点 OR 超时) AND (这句话没翻译过) AND (长度大于1，防止噪音)
                        if (ends_with_punc or is_timeout) and \
                                (current_active_text != self.last_translated_text) and \
                                (len(current_active_text) > 1):
                            self.send_translation(current_active_text)

                        # --- 智能断句核心逻辑 End ---

                time.sleep(0.1)  # 扫描频率可以快一点，捕捉变化

        except Exception as e:
            self.log(f"❌ 监听中断: {e}")

    def ensure_live_captions(self):
        for p in psutil.process_iter(['name', 'pid']):
            if p.info['name'] == 'LiveCaptions.exe': return p.info['pid']
        try:
            auto.SendKeys('{Win}({Ctrl}l)')
        except:
            pass
        time.sleep(3)
        for p in psutil.process_iter(['name', 'pid']):
            if p.info['name'] == 'LiveCaptions.exe': return p.info['pid']
        return None

    def stop(self):
        self.running = False