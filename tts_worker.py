import asyncio
import edge_tts
import pygame
import threading
import os

# 语音包清单 (中文 + 日语 + 西班牙语 + 英语)
VOICE_MAP = {
    "🇨🇳 晓晓 (知性女声)": "zh-CN-XiaoxiaoNeural",
    "🇨🇳 晓伊 (甜美及二次元)": "zh-CN-XiaoyiNeural",
    "🇨🇳 云希 (阳光男声)": "zh-CN-YunxiNeural",
    "👹 东北话 (晓北)": "zh-CN-liaoning-XiaobeiNeural",
    "🇺🇸 英语 - 索尼娅 (Sonia - 英音女)": "en-GB-SoniaNeural",
    "🇯🇵 日语 - 七海 (Nanami)": "ja-JP-NanamiNeural",
    "🇰🇷 韩语 - 善希 (SunHi)": "ko-KR-SunHiNeural",
    "🇪🇸 西语 - 埃尔维拉 (Elvira)": "es-ES-ElviraNeural",
    "🇩🇪 德语 - 卡特佳 (Katja)": "de-DE-KatjaNeural",
    "🇷🇺 俄语 - 斯韦特兰娜 (Svetlana)": "ru-RU-SvetlanaNeural",
    "🇫🇷 法语 - 丹妮丝 (Denise)": "fr-FR-DeniseNeural",
}


class TTSHandler:
    def __init__(self):
        self.is_playing = False
        try:
            pygame.mixer.init()
        except Exception as e:
            print(f"音频设备初始化失败: {e}")

    async def _generate_audio(self, text, voice):
        """生成音频文件"""
        output_file = "temp_tts.mp3"
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(output_file)
        return output_file

    def _play_thread(self, text, voice_short_name):
        """生成并播放 (运行在子线程)"""
        try:
            # 1. 生成音频
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            audio_file = loop.run_until_complete(self._generate_audio(text, voice_short_name))
            loop.close()

            # 2. 播放音频
            if os.path.exists(audio_file):
                # 必须先停止上一个
                if pygame.mixer.music.get_busy():
                    pygame.mixer.music.stop()
                    pygame.mixer.music.unload()

                pygame.mixer.music.load(audio_file)
                pygame.mixer.music.play()
                self.is_playing = True

                # 等待播放结束 (不阻塞 UI)
                while pygame.mixer.music.get_busy() and self.is_playing:
                    pygame.time.Clock().tick(10)

                # 播放结束清理
                pygame.mixer.music.unload()  # 释放文件占用
                self.is_playing = False

                # 尝试删除临时文件 (可选)
                try:
                    os.remove(audio_file)
                except:
                    pass

        except Exception as e:
            print(f"TTS Error: {e}")
            self.is_playing = False

    def speak(self, text, voice_name_key):
        if not text: return

        # 兼容处理：如果传进来的是显示名(Key)，转成 ID(Value)
        # 如果传进来已经是 ID，直接用
        voice_code = VOICE_MAP.get(voice_name_key, voice_name_key)

        # 默认回退
        if not voice_code or voice_code not in VOICE_MAP.values():
            voice_code = "zh-CN-XiaoxiaoNeural"

        # 启动播放线程
        threading.Thread(target=self._play_thread, args=(text, voice_code), daemon=True).start()

    def stop(self):
        self.is_playing = False
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()
        except:
            pass