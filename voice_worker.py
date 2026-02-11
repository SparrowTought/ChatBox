import threading
import speech_recognition as sr
from translator_worker import TranslatorWorker


class VoiceWorker:
    def __init__(self, log_callback, result_callback):
        """
        log_callback: 用于打印日志
        result_callback: 识别并翻译完后，调用这个函数传回给 Main
        """
        self.log = log_callback
        self.on_result = result_callback  # 存下回调函数
        self.running = False

        self.recognizer = sr.Recognizer()
        self.recognizer.dynamic_energy_threshold = True

        # 复用之前的翻译模块
        self.translator = TranslatorWorker(lambda x: None)

    def get_device_list(self):
        """获取所有麦克风设备"""
        devices = []
        try:
            for index, name in enumerate(sr.Microphone.list_microphone_names()):
                try:
                    name_utf = name.encode('utf-8').decode('utf-8')
                except:
                    name_utf = name
                devices.append(f"{index}: {name_utf}")
        except:
            devices = ["默认麦克风"]
        return devices

    def listen_loop(self, target_lang_name, device_index=None):
        self.running = True

        # 初始化麦克风 (如果 device_index 是 None，就是默认麦克风)
        mic_source = sr.Microphone(device_index=device_index)

        with mic_source as source:
            self.log(f"🎤 麦克风已开启 (目标: {target_lang_name})")
            self.log("⏳ 正在校准环境噪音...")
            try:
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
            except:
                pass
            self.log("✅ 开始说话吧！")

            while self.running:
                try:
                    # 1. 监听声音 (5秒一句，防止卡死)
                    audio = self.recognizer.listen(source, timeout=None, phrase_time_limit=5)
                    self.log("🤔 正在识别...")

                    # 2. 识别中文 (Google 接口)
                    # 如果你想说英语，把 language='zh-CN' 改成 'en-US'
                    text = self.recognizer.recognize_google(audio, language='zh-CN')

                    if text:
                        self.log(f"👂 听到: {text}")

                        # 3. 翻译
                        trans_res, src = self.translator.translate_text(text, target_lang_name)

                        # 4. 🔥 关键：把结果传回主程序 (Main 负责让 TTS 说话)
                        self.on_result(text, trans_res, target_lang_name)

                except sr.WaitTimeoutError:
                    pass
                except sr.UnknownValueError:
                    pass  # 没听清
                except Exception as e:
                    if self.running: self.log(f"❌ 错误: {e}")

    def start(self, target_lang, device_index=None):
        if self.running: return
        threading.Thread(target=self.listen_loop, args=(target_lang, device_index), daemon=True).start()

    def stop(self):
        self.running = False