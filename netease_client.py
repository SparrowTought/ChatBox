import threading
import json
import time
import subprocess
import requests
import asyncio
import websockets
import os
import psutil

# 🔥 优化版 JS：减少不必要的 DOM 查询，增加容错
JS_GET_STATE = r"""(() => {
    try {
        const r = { song: '', artist: '', play: false, lyric: '' };

        // 1. 获取标题 (歌名)
        const titleEl = document.querySelector('.main-title') || 
                        document.querySelector('.cmd-space.title span') || 
                        document.querySelector('[class*="title"] span');
        r.song = titleEl?.innerText?.trim() || '';

        // 2. 获取歌手
        const artistEl = document.querySelector('.info.artist') || 
                         document.querySelector('.author');
        r.artist = (artistEl?.innerText || '').replace(/^歌手[：:]/, '').trim();

        // 3. 获取播放状态 (检测暂停按钮是否存在)
        r.play = !!document.querySelector('[data-action="pause"]') || 
                 !!document.querySelector('.icn-pause') ||
                 !!document.querySelector('[title="暂停"]');

        // 4. 获取歌词 (优先抓取当前高亮行)
        // 增加 .lrc-item.on 兼容性
        const lyricEl = document.querySelector('.j-line.z-on') || 
                        document.querySelector('.line.current') || 
                        document.querySelector('.lrc-item.on');

        if (lyricEl) {
            // 移除换行符，将多行歌词（如翻译）合并
            r.lyric = lyricEl.innerText.replace(/[\r\n]+/g, ' ').trim();
        }

        return r;
    } catch (e) { return null; }
})()"""


class NeteaseClient:
    def __init__(self, port=9222):
        self.port = port
        self.data = {"song": "", "artist": "", "play": False, "lyric": ""}
        self.running = False
        self.thread = None
        self.ncm_path = r""  # 留空，等待 UI 赋值

    def find_and_launch_netease(self):
        """查找并以调试模式重启网易云 (逻辑优化版)"""

        # 1. 快速检查：如果端口通了，直接返回，绝不浪费时间扫描进程
        try:
            requests.get(f"http://127.0.0.1:{self.port}/json", timeout=0.5)
            print("✅ 网易云接口已就绪 (无需重启)")
            return True
        except:
            pass  # 端口不通，说明需要处理

        print("🔄 端口未开启，准备重启网易云...")

        # 2. 确定目标路径 (优先级：UI设置 > 自动查找)
        target_path = None
        if self.ncm_path and os.path.exists(self.ncm_path):
            target_path = self.ncm_path
            print(f"📂 使用配置路径: {target_path}")
        else:
            print("🔍 正在搜索 cloudmusic.exe ...")
            # 只遍历一次进程列表
            for p in psutil.process_iter(['name', 'exe']):
                if p.info['name'] == 'cloudmusic.exe' and p.info['exe']:
                    target_path = p.info['exe']
                    print(f"🔍 自动找到路径: {target_path}")
                    break

        if not target_path:
            print("❌ 未找到网易云路径，请手动运行网易云或在设置中指定路径")
            return False

        # 3. 杀掉所有旧进程 (必须杀干净才能释放端口)
        print("🔪 正在关闭旧进程...")
        killed_any = False
        for p in psutil.process_iter(['name']):
            if p.info['name'] == 'cloudmusic.exe':
                try:
                    p.kill()
                    killed_any = True
                except:
                    pass

        if killed_any:
            time.sleep(2)  # 给系统一点时间清理句柄

        # 4. 带调试参数启动
        try:
            # 更新路径缓存
            self.ncm_path = target_path
            cmd = [target_path, f"--remote-debugging-port={self.port}"]
            subprocess.Popen(cmd)
            print(f"🚀 已重启网易云: {target_path}")

            # 等待启动 (最多等 10 秒)
            for i in range(10):
                try:
                    requests.get(f"http://127.0.0.1:{self.port}/json", timeout=0.5)
                    print("✅ 接口连接成功！")
                    return True
                except:
                    time.sleep(1)
                    print(f"⏳ 等待启动 ({i + 1}/10)...")

            return False
        except Exception as e:
            print(f"❌ 启动失败: {e}")
            return False

    async def _ws_loop(self):
        uri = None
        while self.running:
            try:
                # 1. 获取 WebSocket URL (如果还没获取到)
                if not uri:
                    try:
                        res = requests.get(f"http://127.0.0.1:{self.port}/json", timeout=1)
                        pages = res.json()
                        if pages:
                            # 优先找 title 不为空的页面，或者直接用第一个
                            for page in pages:
                                if "webSocketDebuggerUrl" in page:
                                    uri = page["webSocketDebuggerUrl"]
                                    break
                    except:
                        pass  # 还没准备好，稍后重试

                # 2. 连接并循环查询
                if uri:
                    async with websockets.connect(uri) as ws:
                        print("🔗 实时数据链路已连接")
                        msg_id = 0

                        while self.running:
                            msg_id += 1
                            req = {
                                "id": msg_id,
                                "method": "Runtime.evaluate",
                                "params": {"expression": JS_GET_STATE, "returnByValue": True}
                            }
                            await ws.send(json.dumps(req))

                            # 等待回包 (超时保护)
                            try:
                                resp = await asyncio.wait_for(ws.recv(), timeout=1.0)
                                res_json = json.loads(resp)

                                if res_json.get("id") == msg_id:
                                    val = res_json.get("result", {}).get("result", {}).get("value")
                                    if val:
                                        self.data = val
                            except asyncio.TimeoutError:
                                print("⚠️ 数据读取超时，跳过本次")

                            # 🔥 关键优化：大幅缩短休眠时间 (0.15秒)
                            # 这样歌词才会流畅，不会卡
                            await asyncio.sleep(1)

            except Exception as e:
                # print(f"连接断开/重连中: {e}")
                uri = None
                await asyncio.sleep(2)  # 出错后等待时间稍长一点

    def start(self):
        if self.find_and_launch_netease():
            self.running = True
            if self.thread is None or not self.thread.is_alive():
                self.thread = threading.Thread(target=lambda: asyncio.run(self._ws_loop()), daemon=True)
                self.thread.start()

    def get_info(self):
        """返回数据 (即使暂停也返回，防止闪烁)"""
        # 只要有歌名就返回，不管状态如何
        if self.data.get("song"):
            return {
                "song": self.data.get("song", ""),
                "artist": self.data.get("artist", ""),
                "lyric": self.data.get("lyric", ""),
                "is_playing": self.data.get("play", False)
            }
        return None