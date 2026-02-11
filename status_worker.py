import time
import psutil
import win32gui
import win32process
import win32api
import pynvml
import comtypes
import threading
import requests
import re
import json
from controller import controller
from config import APP_CONFIG

try:
    from netease_client import NeteaseClient
except ImportError:
    print("❌ 错误: 找不到 netease_client.py")
    NeteaseClient = None


class StatusWorker:
    def __init__(self, update_ui_callback):
        self.running = False
        self.update_ui = update_ui_callback

        # 资源句柄
        self.gpu_handle = None
        self.pid_cache = {}

        # HP 系统数据
        self.max_hp = 60
        self.current_hp = 60
        self.hp_drain_amount = 1
        self.hp_regen_base = 2

        # 缓存与计时器
        self.last_hw_update = 0
        self.cached_hw_info = "等待获取..."
        self.last_window_update = 0
        self.cached_window_info = ("", "")
        self.last_sent_msg = ""
        self.last_osc_time = 0

        # 天气专用变量
        self.cached_weather = ""
        self.last_weather_time = 0
        self.is_fetching_weather = False

        # ==========================================
        # 🔥🔥🔥 心知天气配置 (Seniverse) 🔥🔥🔥
        # ==========================================

        # 1. 心知天气 API Key (私钥)
        # 注册地址: https://www.seniverse.com
        self.xinzhi_key = "SQP9VsDdmvTn0KU1x"

        # 2. 城市名 (留空 "" 则自动检测，填了则强制使用)
        self.city_name = ""
        # ==========================================

        # 网易云客户端
        if NeteaseClient:
            self.ncm_client = NeteaseClient(port=9222)
        else:
            self.ncm_client = None

        # GPU 初始化
        try:
            pynvml.nvmlInit()
            self.gpu_handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        except:
            self.gpu_handle = None

    def get_system_idle_time(self):
        try:
            last_input_tick = win32api.GetLastInputInfo()
            current_tick = win32api.GetTickCount()
            idle_sec = (current_tick - last_input_tick) / 1000.0
            return idle_sec
        except:
            return 0

    def get_hp_bar(self):
        bar_len = 3
        filled = int(bar_len * self.current_hp // self.max_hp)
        bar = "█" * filled + "░" * (bar_len - filled)

        if self.current_hp <= 0:
            icon = "💀"
        elif self.current_hp < (self.max_hp * 0.4):
            icon = "💔"
        else:
            icon = "❤️"
        return f"{icon}[{bar}] {int(self.current_hp)}/60"

    def get_auto_city(self):
        """双重保险获取 IP 城市"""
        # 1. ip-api
        try:
            resp = requests.get("http://ip-api.com/json/?lang=zh-CN", timeout=3)
            if resp.status_code == 200:
                data = resp.json()
                if data.get('status') == 'success' and data.get('city'):
                    city = data['city'].replace("市", "")
                    print(f"✅ 定位成功 (ip-api): {city}")
                    return city
        except:
            pass

        # 2. 太平洋
        try:
            resp = requests.get("http://whois.pconline.com.cn/ipJson.jsp?json=true", timeout=3)
            if resp.status_code == 200:
                text = resp.content.decode('gbk').strip()
                data = json.loads(text)
                if data.get('city'):
                    city = data['city'].replace("市", "")
                    print(f"✅ 定位成功 (pconline): {city}")
                    return city
        except:
            pass

        # 3. 搜狐
        try:
            resp = requests.get("http://pv.sohu.com/cityjson?ie=utf-8", timeout=3)
            if resp.status_code == 200:
                match = re.search(r'"cname":\s*"(.*?)"', resp.text)
                if match:
                    city = match.group(1).replace("省", "").replace("市", "").replace("自治区", "")
                    print(f"✅ 定位成功 (sohu): {city}")
                    return city
        except:
            pass

        print("❌ 定位失败，使用默认: 北京")
        return "北京"

    def update_weather_async(self):
        def _task():
            if "请在这里" in self.xinzhi_key:
                self.cached_weather = "📍 请配置心知Key"
                self.is_fetching_weather = False
                return

            try:
                # 1. 确定城市
                target_city = self.city_name
                if not target_city:
                    target_city = self.get_auto_city()

                # 2. 调用心知天气 API
                # 文档: https://seniverse.yuque.com/hyper_data/api_v3/nyiu3t
                api_url = "https://api.seniverse.com/v3/weather/now.json"
                params = {
                    "key": self.xinzhi_key,
                    "location": target_city,
                    "language": "zh-Hans",
                    "unit": "c"
                }

                resp = requests.get(api_url, params=params, timeout=5)

                if resp.status_code == 200:
                    data = resp.json()


                    if "results" in data and len(data["results"]) > 0:
                        result = data["results"][0]
                        print(result)
                        loc = result.get("location", {})
                        now = result.get("now", {})

                        city_name = loc.get("name", target_city)
                        text = now.get("text", "")
                        temp = now.get("temperature", "")


                        # 组合: 北京 阴 25°C
                        self.cached_weather = f"{city_name} {text} {temp}°C"
                        print(f"✅ 天气更新: {self.cached_weather}")
                    else:
                        self.cached_weather = "数据解析失败"
                elif resp.status_code == 403:
                    self.cached_weather = "大概是因为开Vpn访问不到"
                elif resp.status_code == 404:
                    self.cached_weather = f"找不到城市: {target_city}"
                else:
                    self.cached_weather = f"接口错误: {resp.status_code}"

            except Exception as e:
                print(f"Weather Error: {e}")
                self.cached_weather = "📍 获取失败"
            finally:
                self.is_fetching_weather = False

        self.is_fetching_weather = True
        threading.Thread(target=_task, daemon=True).start()

    def get_weather_info(self):
        now = time.time()

        if now - self.last_weather_time > 1800:
            if not self.is_fetching_weather:
                self.last_weather_time = now
                self.update_weather_async()
        return self.cached_weather

    def get_hardware_stats(self):
        now = time.time()
        if now - self.last_hw_update < 2.0:
            return self.cached_hw_info
        try:
            cpu = psutil.cpu_percent(interval=None)
            gpu = 0
            vram = "N/A"
            if self.gpu_handle:
                try:
                    util = pynvml.nvmlDeviceGetUtilizationRates(self.gpu_handle)
                    gpu = util.gpu
                    mem = pynvml.nvmlDeviceGetMemoryInfo(self.gpu_handle)
                    vram = f"{mem.used / 1024 ** 3:.1f}G"
                except:
                    pass
            self.cached_hw_info = f"📊 CPU:{int(cpu)}% GPU:{gpu}% 显存:{vram}"
            self.last_hw_update = now
        except:
            self.cached_hw_info = "📊 硬件获取失败"
        return self.cached_hw_info

    def get_active_window(self):
        now = time.time()
        if now - self.last_window_update < 1.0:
            return self.cached_window_info
        try:
            hwnd = win32gui.GetForegroundWindow()
            if not hwnd: return None, None
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if len(self.pid_cache) > 100: self.pid_cache.clear()
            if pid not in self.pid_cache:
                try:
                    p = psutil.Process(pid)
                    self.pid_cache[pid] = p.name().lower()
                except:
                    return None, None
            self.cached_window_info = (self.pid_cache[pid], win32gui.GetWindowText(hwnd))
            self.last_window_update = now
            return self.cached_window_info
        except:
            return None, None

    def clean_browser_title(self, title):
        if " " in title:
            title = title.split(" ")[0]
        return title[:20]

    def manage_music_service(self):
        if not self.ncm_client: return None
        if APP_CONFIG["show_music"] and not self.ncm_client.running:
            self.ncm_client.ncm_path = APP_CONFIG["ncm_path"]
            self.ncm_client.start()
        elif not APP_CONFIG["show_music"] and self.ncm_client.running:
            self.ncm_client.running = False
            self.ncm_client.data = {"song": "", "artist": "", "play": False}

        if APP_CONFIG["show_music"]:
            return self.ncm_client.get_info()
        return None

    def restart_netease(self):
        if not self.ncm_client: return

        def _task():
            self.ncm_client.ncm_path = APP_CONFIG["ncm_path"]
            self.update_ui("🔄 重启网易云监听...")
            success = self.ncm_client.find_and_launch_netease()
            if success:
                self.update_ui("✅ 网易云连接成功")
            else:
                self.update_ui("❌ 启动失败")

        threading.Thread(target=_task, daemon=True).start()

    def run(self):
        comtypes.CoInitialize()
        self.running = True
        self.update_ui("🟢 显示出错就试试关了软件再开，如果不行就是Key用光了或者有Bug。。。。")

        while self.running:
            try:
                lines = []
                state_msg = "⚪ 待机"

                # 1. HP
                if APP_CONFIG["show_time_hp"]:
                    idle_seconds = self.get_system_idle_time()
                    if idle_seconds > 5:
                        self.current_hp = max(0, self.current_hp - self.hp_drain_amount)
                        state_msg = "💤 挂机中"
                    else:
                        self.current_hp = min(self.max_hp, self.current_hp + self.hp_regen_base)
                        state_msg = "🔥 活跃中"
                    time_str = time.strftime("%H:%M")
                    base_text = f"🕒 {time_str} | {self.get_hp_bar()}"
                    hp_color = APP_CONFIG.get("time_hp_color", "")
                    lines.append(f"<color={hp_color}>{base_text}</color>" if hp_color else base_text)

                # 2. Window
                if APP_CONFIG["show_process"]:
                    proc, title = self.get_active_window()
                    status_text = "摸鱼中..."
                    if proc:
                        if "chrome" in proc or "msedge" in proc:
                            clean_title = self.clean_browser_title(title)
                            status_text = f"浏览: {clean_title}" if clean_title else "浏览网页"
                        elif "vrchat" in proc:
                            status_text = "VRChat"
                        elif "cloudmusic" in proc:
                            status_text = "网易云音乐"
                        elif "python" in proc:
                            status_text = "ChatBox 助手"
                        else:
                            status_text = f"操作: {proc.replace('.exe', '').capitalize()}"
                    lines.append(status_text)

                # 3. Hardware
                if APP_CONFIG["show_hardware"]:
                    lines.append(self.get_hardware_stats())

                # 4. Weather
                if APP_CONFIG["show_weather"]:
                    w = self.get_weather_info()
                    if w: lines.append(f"📍 {w}")

                # 5. Music
                music_data = self.manage_music_service()
                music_display = "已关闭" if not APP_CONFIG["show_music"] else "无"
                sleep_time = APP_CONFIG.get("refresh_interval", 1.5)
                if music_data:
                    music_display = music_data['song']
                    if music_data.get('is_playing'):
                        lines.append(f"🎵 {music_data['song']} - {music_data['artist']}")
                        if APP_CONFIG["show_lyrics"] and music_data.get('lyric'):
                            lines.append(f"💬 {music_data['lyric']}")
                            sleep_time = APP_CONFIG["refresh_interval"]

                # Send
                final_msg = "\n".join(lines)
                now = time.time()
                if final_msg and (final_msg != self.last_sent_msg or now - self.last_osc_time > 5):
                    controller.send_osc(final_msg, is_manual=False)
                    self.last_sent_msg = final_msg
                    self.last_osc_time = now

                # UI Update
                if now % 1.0 < 0.2:
                    hp_text = f"{int(self.current_hp)}/60" if APP_CONFIG["show_time_hp"] else "--"
                    weather_status = self.cached_weather if APP_CONFIG["show_weather"] else "关"
                    self.update_ui(f"{state_msg}\nHP: {hp_text}\n{weather_status}\n🎵: {music_display}")

                time.sleep(max(0.1, sleep_time))
            except Exception as e:
                print(f"Loop Error: {e}")
                time.sleep(1)

    def stop(self):
        self.running = False
        if self.ncm_client: self.ncm_client.running = False
        try:
            pynvml.nvmlShutdown()
        except:
            pass