import time
import threading
import psutil
import uiautomation as auto
import comtypes
from openai import OpenAI
from config import APP_CONFIG
from controller import controller
import asyncio
import edge_tts
import pygame
import io
import threading
import time
# 🔥🔥🔥 1. 导入刚才写的免费 TTS 🔥🔥🔥


class EdgeTTSEngine:
    def __init__(self):
        try:
            pygame.mixer.init()
        except:
            pass
        # 🔥 新增：标志位
        self.is_speaking = False

    async def _generate_and_play(self, text, voice):
        try:
            # 🔥 开始说话：举旗
            self.is_speaking = True

            communicate = edge_tts.Communicate(text, voice)
            audio_data = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data += chunk["data"]

            if audio_data:
                self._play_memory(audio_data)

            # 🔥 等待播放结束
            while pygame.mixer.music.get_busy():
                await asyncio.sleep(0.1)

        except Exception as e:
            print(f"❌ TTS异常: {e}")
        finally:
            # 🔥 说完了：降旗
            self.is_speaking = False

    def _play_memory(self, data):
        try:
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.stop()
            sound_stream = io.BytesIO(data)
            pygame.mixer.music.load(sound_stream)
            pygame.mixer.music.play()
        except Exception as e:
            print(f"播放失败: {e}")

    def speak(self, text, voice="zh-CN-XiaoyiNeural"):
        if not text: return
        threading.Thread(target=lambda: asyncio.run(self._generate_and_play(text, voice)), daemon=True).start()

    def stop(self):
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
        self.is_speaking = False


class AILiveCaptionWorker:
    def __init__(self, log_callback):
        self.running = False
        self.log = log_callback
        self.client = None
        self.history = []

        # 缓冲相关
        self.last_full_text = ""  # 上一次读取到的完整字幕框内容
        self.buffer_text = ""  # 当前正在积累的、还没发送给AI的这一段话
        self.last_update_time = time.time()  # 上一次字幕变动的时间

        # 初始化 TTS
        self.log(">>> 正在初始化微软 TTS (免费版)...")
        self.tts = EdgeTTSEngine()
        self.voice_id = "zh-CN-XiaoyiNeural"

        # 雀荷人设
        self.system_prompt = """
        你现在的身份是 VRChat 中的虚拟助手，名字叫“雀荷”。
        设定：
        1. 性格：VRChat老玩家，有点毒舌但很热心。
        2. 说话风格：中文，简短(30字内)，口语化，不要用书面语。
        3. 任务：对方会说一段完整的话，请根据内容进行互动或吐槽。
        """

    def init_ai(self):
        """初始化 DeepSeek"""
        api_key = "sk-5ab40caf25f94327be03b80c062340ad"
        if not api_key:
            self.log("❌ 错误: config.py 未配置 DeepSeek Key")
            return False
        try:
            self.client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
            self.history = [{"role": "system", "content": self.system_prompt}]
            self.log("✅ AI 引擎已就绪")
            return True
        except Exception as e:
            self.log(f"❌ AI 连接失败: {e}")
            return False

    def is_captions_running(self):
        for p in psutil.process_iter(['name']):
            if p.info['name'] == 'LiveCaptions.exe': return True
        return False

    def launch_captions(self):
        if self.is_captions_running():
            self.log(">>> 字幕程序已在运行")
            return
        self.log(">>> 正在启动 Win11 实时字幕...")
        try:
            auto.SendKeys('{Win}({Ctrl}l)')
            time.sleep(3)
        except Exception as e:
            self.log(f"❌ 启动失败: {e}")

    # 🔥🔥🔥 修复点：加回这个函数 🔥🔥🔥
    def kill_captions(self):
        """强制关闭 Win11 字幕进程"""
        self.log(">>> 正在关闭字幕程序...")
        killed = False
        for p in psutil.process_iter(['name']):
            if p.info['name'] == 'LiveCaptions.exe':
                try:
                    p.kill()
                    killed = True
                except:
                    pass
        if killed:
            self.log("✅ 字幕程序已关闭")
        else:
            self.log(">>> 字幕程序未运行")

    def call_ai(self, text):
        if not self.client: return

        self.log(f"👂 收到整段: {text}")

        # 维护上下文
        self.history.append({"role": "user", "content": text})
        if len(self.history) > 10:
            self.history = [self.history[0]] + self.history[-6:]

        try:
            # 请求 DeepSeek R1
            resp = self.client.chat.completions.create(
                model="deepseek-reasoner",
                messages=self.history,
                temperature=0.6,
                stream=False
            )
            reply = resp.choices[0].message.content.strip()

            self.log(f"🤖 雀荷: {reply}")
            self.history.append({"role": "assistant", "content": reply})

            # 发送 OSC
            controller.send_osc(f"🤖 {reply}", is_manual=True)

            # TTS 朗读
            self.log(f"🔊 正在朗读...")
            self.tts.speak(reply, self.voice_id)

        except Exception as e:
            self.log(f"⚠️ AI 思考出错: {e}")

    def run(self):
        """主循环"""
        comtypes.CoInitialize()

        if not self.init_ai(): return
        self.launch_captions()

        # 获取 PID
        pid = None
        for _ in range(5):
            for p in psutil.process_iter(['name', 'pid']):
                if p.info['name'] == 'LiveCaptions.exe':
                    pid = p.info['pid']
                    break
            if pid: break
            time.sleep(1)

        if not pid:
            self.log("❌ 未找到字幕进程")
            return

        window = None
        try:
            w = auto.WindowControl(searchDepth=1, ProcessId=pid, ClassName="LiveCaptionsDesktopWindow")
            if w.Exists(0, 0): window = w
        except:
            pass

        if not window:
            self.log("❌ 未挂钩到字幕窗口")
            return

        self.running = True
        self.log(">>> 🎧 雀荷已上线 (整段识别模式)")

        while self.running:
            try:
                # 1. AI说话时暂停读取（且更新基准，防止回环）
                if self.tts.is_speaking:
                    try:
                        text_el = window.TextControl(searchDepth=10, AutomationId="CaptionsTextBlock")
                        if text_el.Exists(0, 0):
                            self.last_full_text = text_el.Name
                    except:
                        pass
                    time.sleep(0.1)
                    continue

                # 2. 读取字幕
                text_el = window.TextControl(searchDepth=10, AutomationId="CaptionsTextBlock")
                if text_el.Exists(0, 0):
                    current_full_text = text_el.Name

                    # 增量更新逻辑
                    if len(current_full_text) > len(self.last_full_text):
                        if current_full_text.startswith(self.last_full_text):
                            new_part = current_full_text[len(self.last_full_text):]
                            self.buffer_text += new_part
                            self.last_update_time = time.time()
                        else:
                            self.buffer_text += current_full_text
                            self.last_update_time = time.time()
                        self.last_full_text = current_full_text
                    elif current_full_text != self.last_full_text:
                        self.last_full_text = current_full_text
                        self.last_update_time = time.time()

                # 3. 智能断句
                if self.buffer_text.strip():
                    now = time.time()
                    clean_text = self.buffer_text.strip()
                    silence_duration = now - self.last_update_time

                    has_terminal_punc = clean_text.endswith(('。', '？', '！', '…', '.', '?', '!'))
                    should_send = False

                    # 策略：有标点等1秒，无标点等2.5秒
                    if has_terminal_punc and silence_duration > 1.0:
                        should_send = True
                    elif not has_terminal_punc and silence_duration > 2.5:
                        should_send = True

                    if should_send:
                        if len(clean_text) > 2:
                            self.call_ai(clean_text)
                        self.buffer_text = ""

                time.sleep(0.1)
            except Exception as e:
                time.sleep(1)

    def stop(self):
        self.running = False
        if hasattr(self, 'tts'):
            self.tts.stop()
        # 顺便关闭字幕程序
        self.kill_captions()