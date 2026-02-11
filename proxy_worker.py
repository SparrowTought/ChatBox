import requests
import re
import pyperclip  # 记得 pip install pyperclip

# ================= 配置 =================
# 伪装头
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
# Cookie (选填)
BILI_COOKIE = ''


# =======================================

class VideoProxyServer:
    def __init__(self, log_callback=print):
        self.log = log_callback

        # API 地址
        self.api_live_room_init = 'https://api.live.bilibili.com/room/v1/Room/room_init'
        self.api_live_playurl = 'https://api.live.bilibili.com/xlive/web-room/v1/index/getRoomPlayInfo'
        self.api_pagelist = 'https://api.bilibili.com/x/player/pagelist'
        self.api_playurl = 'https://api.bilibili.com/x/player/playurl'
        self.api_view = 'https://api.bilibili.com/x/web-interface/view'

        self.headers = {
            'User-Agent': USER_AGENT,
            'Referer': 'https://www.bilibili.com/',
            'Cookie': BILI_COOKIE
        }

    # ------------------ 通用工具 ------------------
    def resolve_redirect(self, url):
        """处理 b23.tv 短链"""
        if 'b23.tv' in url:
            try:
                resp = requests.head(url, headers=self.headers, allow_redirects=True)
                return resp.url
            except:
                return url
        return url

    # ------------------ 📺 视频解析 (VOD) ------------------
    def extract_bvid(self, url):
        match = re.search(r'(BV[a-zA-Z0-9]+)', url)
        return match.group(1) if match else None

    def get_vod_direct_url(self, bvid):
        """获取视频 MP4 直链"""
        # 1. 先拿 CID
        try:
            res = requests.get(self.api_pagelist, params={'bvid': bvid}, headers=self.headers)
            cid = res.json()['data'][0]['cid']
        except:
            return None, "CID获取失败"

        # 2. 拿直链 (platform=html5)
        params = {
            'bvid': bvid, 'cid': cid, 'qn': '116',
            'platform': 'html5', 'high_quality': '1'
        }
        try:
            res = requests.get(self.api_playurl, params=params, headers=self.headers)
            url = res.json()['data']['durl'][0]['url']
            return url, "MP4 直链"
        except:
            return None, "直链获取失败"

    # ------------------ 📡 直播解析 (Live) ------------------
    def extract_room_id(self, url):
        match = re.search(r'live\.bilibili\.com/(\d+)', url)
        return match.group(1) if match else None

    def get_real_room_id(self, short_id):
        """获取真实房间号"""
        try:
            res = requests.get(self.api_live_room_init, params={'id': short_id}, headers=self.headers)
            data = res.json()
            if data['code'] == 0:
                return data['data']['room_id'], data['data']['live_status']
        except:
            pass
        return short_id, 0

    def get_live_direct_url(self, room_id):
        """🔥 核心：获取直播 m3u8 直链"""
        real_id, status = self.get_real_room_id(room_id)
        if status != 1:
            return None, "直播间未开播"

        params = {
            'room_id': real_id,
            'protocol': '0,1',  # http_stream, http_hls
            'format': '0,1,2',  # flv, ts, fmp4
            'codec': '0',  # avc
            'qn': '10000',  # 原画
            'platform': 'web',
            'ptype': '8'
        }

        try:
            res = requests.get(self.api_live_playurl, params=params, headers=self.headers)
            data = res.json()

            # 提取流信息
            streams = data['data']['playurl_info']['playurl']['stream']

            target_url = None
            format_name = ""

            # 策略：优先找 m3u8 (http_hls)，因为 VRChat 支持最好
            for stream in streams:
                if stream['protocol_name'] == 'http_hls':
                    for fmt in stream['format']:
                        # 找到 m3u8 地址并拼接
                        base_url = fmt['codec'][0]['base_url']
                        url_info = fmt['codec'][0]['url_info'][0]
                        # 拼接逻辑：host + base + extra
                        target_url = url_info['host'] + base_url + url_info['extra']
                        format_name = "m3u8 (HLS)"
                        break
                if target_url: break

            # 如果没有 m3u8，找 flv (http_stream)
            if not target_url:
                for stream in streams:
                    if stream['protocol_name'] == 'http_stream':
                        for fmt in stream['format']:
                            base_url = fmt['codec'][0]['base_url']
                            url_info = fmt['codec'][0]['url_info'][0]
                            target_url = url_info['host'] + base_url + url_info['extra']
                            format_name = "flv"
                            break

            if target_url:
                return target_url, f"直播源 [{format_name}]"
            return None, "未找到有效流"

        except Exception as e:
            return None, f"解析错误: {e}"

    # ------------------ 入口 ------------------
    def resolve_url(self, url):
        self.log(f">>> 正在提取纯直链: {url}")
        url = self.resolve_redirect(url)

        # 1. 判断是直播还是视频
        room_id = self.extract_room_id(url)
        if room_id:
            self.log(f"📡 检测到直播间号: {room_id}")
            direct_url, msg = self.get_live_direct_url(room_id)
            if direct_url:
                self.log(f"✅ 获取成功: {msg}")
                self.log("⚠️ 警告: 此链接为 B站原始源，VRChat 可能因防盗链无法播放")
                return direct_url, f"直播: {room_id}"
            else:
                self.log(f"❌ 失败: {msg}")
                return None, None

        # 2. 视频逻辑
        bvid = self.extract_bvid(url)
        if bvid:
            direct_url, msg = self.get_vod_direct_url(bvid)
            if direct_url:
                self.log(f"✅ 获取成功: {msg}")
                return direct_url, f"视频: {bvid}"

        self.log("❌ 无法识别链接或解析失败")
        return None, None