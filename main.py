import tkinter as tk
from tkinter import scrolledtext, font, ttk, filedialog, messagebox
import threading
import os
import pyperclip  # 记得 pip install pyperclip

from tts_worker import TTSHandler, VOICE_MAP
from controller import controller
from status_worker import StatusWorker
from translator_worker import TranslatorWorker
from config import APP_CONFIG, AUTO_TTS_MAP
from doubao_worker import AILiveCaptionWorker
# 🔥 必须导入这个，否则无法解析
from proxy_worker import VideoProxyServer
from fortune_worker import CyberTaoist # 导入算命引擎
# 确保导入了 controller
from controller import controller

class VRCSuiteUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("雀荷的 VRChat 指挥中心")
        self.root.geometry("1100x700")
        self.root.minsize(1000, 600)  # 稍微调小了限制

        # 配色统一
        self.colors = {
            "bg": "#121212",
            "panel": "#1b1b1b",
            "card": "#202020",
            "sidebar": "#171717",
            "sidebar_hover": "#232323",
            "sidebar_active": "#007ACC",
            "text": "#E8E8E8",
            "muted": "#9A9A9A",
            "accent": "#007ACC",
            "accent_hover": "#1890E0",
            "success": "#00D9B8",
            "warn": "#FFCC00",
            "danger": "#E24A4A",
            "input_bg": "#2A2A2A",
            "border": "#2f2f2f",
        }
        self.root.configure(bg=self.colors["bg"])

        self.fonts = {
            "h1": font.Font(family="Microsoft YaHei UI", size=16, weight="bold"),
            "h2": font.Font(family="Microsoft YaHei UI", size=12, weight="bold"),
            "body": font.Font(family="Microsoft YaHei UI", size=11),
            "small": font.Font(family="Microsoft YaHei UI", size=9),
            "mono": font.Font(family="Consolas", size=11),
        }

        self.nav_buttons = {}
        self.current_page = None
        self.trans_thread = None
        self._check_vars = []

        # --- 初始化 Workers ---
        self.translator_bot = TranslatorWorker(self.log_to_terminal)
        self.tts_bot = TTSHandler()
        self.status_bot = StatusWorker(self.update_status_label)
        self.live_caption_bot = AILiveCaptionWorker(self.log_to_ai_terminal)

        # 🔥 初始化视频解析器 (传入 print 作为一个简单的日志占位，因为我们用弹窗提示)
        self.proxy_bot = VideoProxyServer(print)

        self.live_caption_thread = None

        self.setup_ttk_style()
        self.setup_layout()

        # 启动状态监控线程
        threading.Thread(target=self.status_bot.run, daemon=True).start()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------ 基础样式 ------------------------
    def setup_ttk_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(
            "Modern.TCombobox",
            fieldbackground=self.colors["input_bg"],
            background=self.colors["input_bg"],
            foreground=self.colors["text"],
            arrowcolor=self.colors["text"],
            bordercolor=self.colors["border"],
        )

    def style_button(self, btn, normal_bg, hover_bg):
        btn.configure(
            bg=normal_bg,
            fg="white",
            bd=0,
            activeforeground="white",
            activebackground=hover_bg,
            cursor="hand2",
        )

        def on_enter(_):
            if str(btn["state"]) != "disabled":
                btn.configure(bg=hover_bg)

        def on_leave(_):
            if str(btn["state"]) != "disabled":
                btn.configure(bg=normal_bg)

        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)

    def make_card(self, parent, title=None):
        card = tk.Frame(
            parent,
            bg=self.colors["card"],
            highlightthickness=1,
            highlightbackground=self.colors["border"],
        )
        if title:
            tk.Label(
                card,
                text=title,
                font=self.fonts["h2"],
                bg=self.colors["card"],
                fg=self.colors["text"],
                anchor="w",
            ).pack(fill="x", padx=12, pady=(10, 4))
            tk.Frame(card, bg=self.colors["border"], height=1).pack(fill="x", padx=12)

        content = tk.Frame(card, bg=self.colors["card"])
        content.pack(fill="both", expand=True, padx=12, pady=12)
        return card, content

    # ------------------------ 布局 ------------------------
    def setup_layout(self):
        # Sidebar
        self.sidebar = tk.Frame(self.root, bg=self.colors["sidebar"], width=190)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        tk.Label(
            self.sidebar,
            text="VRC\nSuite",
            bg=self.colors["sidebar"],
            fg=self.colors["accent"],
            font=("Impact", 25),
            justify="center",
        ).pack(pady=(24, 16))

        tk.Frame(self.sidebar, bg=self.colors["border"], height=1).pack(fill="x", padx=14, pady=(0, 8))
        # 在你的导航栏或者工具栏里加这个按钮
        btn_open_fortune = tk.Button(
            self.sidebar,  # 或者你的 content_area
            text="☯ 赛博道长",
            command=self.open_fortune_window,  # 绑定弹窗函数
            bg="#1A1A1A", fg="#FFD700", font=("楷体", 12, "bold")
        )
        btn_open_fortune.pack(pady=10, fill="x")
        nav_items = [
            ("status", "📊 状态监控", self.show_status_page),
            ("ai", "🧠 AI 回复", self.show_ai_page),
            ("trans", "💬 翻译终端", self.show_trans_page),
            ("tts", "🗣 语音合成", self.show_tts_page),
        ]
        for key, text, cmd in nav_items:
            self.nav_buttons[key] = self.create_nav_button(text, cmd)

        # 底部状态
        bottom = tk.Frame(self.sidebar, bg=self.colors["sidebar"])
        bottom.pack(side="bottom", fill="x", pady=10)
        tk.Frame(bottom, bg=self.colors["border"], height=1).pack(fill="x", padx=14, pady=(0, 8))
        self.lbl_deepl = tk.Label(
            bottom,
            text=controller.deepl_status,
            bg=self.colors["sidebar"],
            fg=self.colors["muted"],
            font=self.fonts["small"],
            wraplength=160,
            justify="left",
        )
        self.lbl_deepl.pack(fill="x", padx=12)

        # Content
        self.content_area = tk.Frame(self.root, bg=self.colors["bg"])
        self.content_area.pack(side="right", fill="both", expand=True)

        self.frame_status = tk.Frame(self.content_area, bg=self.colors["bg"])
        self.frame_trans = tk.Frame(self.content_area, bg=self.colors["bg"])
        self.frame_tts = tk.Frame(self.content_area, bg=self.colors["bg"])
        self.frame_ai = tk.Frame(self.content_area, bg=self.colors["bg"])

        self.setup_status_page()
        self.setup_trans_page()
        self.setup_tts_page()
        self.setup_ai_page()

        self.show_status_page()

    def create_nav_button(self, text, cmd):
        wrap = tk.Frame(self.sidebar, bg=self.colors["sidebar"])
        wrap.pack(fill="x", padx=10, pady=3)

        bar = tk.Frame(wrap, bg=self.colors["sidebar"], width=4)
        bar.pack(side="left", fill="y")

        btn = tk.Label(
            wrap,
            text=text,
            bg=self.colors["sidebar"],
            fg=self.colors["text"],
            font=self.fonts["body"],
            anchor="w",
            padx=12,
            pady=10,
            cursor="hand2",
        )
        btn.pack(side="left", fill="x", expand=True)

        def enter(_):
            if self.current_page != text:
                wrap.configure(bg=self.colors["sidebar_hover"])
                btn.configure(bg=self.colors["sidebar_hover"])

        def leave(_):
            if self.current_page != text:
                wrap.configure(bg=self.colors["sidebar"])
                btn.configure(bg=self.colors["sidebar"])

        def click(_):
            cmd()

        for w in (wrap, btn):
            w.bind("<Enter>", enter)
            w.bind("<Leave>", leave)
            w.bind("<Button-1>", click)

        return {"wrap": wrap, "bar": bar, "btn": btn, "id": text}

    def set_active_nav(self, key):
        for k, comp in self.nav_buttons.items():
            active = (k == key)
            comp["wrap"].configure(bg=self.colors["sidebar_hover"] if active else self.colors["sidebar"])
            comp["btn"].configure(bg=self.colors["sidebar_hover"] if active else self.colors["sidebar"])
            comp["bar"].configure(bg=self.colors["sidebar_active"] if active else self.colors["sidebar"])
        self.current_page = self.nav_buttons[key]["id"]

    def show_status_page(self):
        self._hide_all_frames()
        self.frame_status.pack(fill="both", expand=True, padx=18, pady=18)
        self.set_active_nav("status")

    def show_trans_page(self):
        self._hide_all_frames()
        self.frame_trans.pack(fill="both", expand=True, padx=18, pady=18)
        self.set_active_nav("trans")

    def show_tts_page(self):
        self._hide_all_frames()
        self.frame_tts.pack(fill="both", expand=True, padx=18, pady=18)
        self.set_active_nav("tts")

    def show_ai_page(self):
        self._hide_all_frames()
        self.frame_ai.pack(fill="both", expand=True, padx=18, pady=18)
        self.set_active_nav("ai")

    def _hide_all_frames(self):
        self.frame_status.pack_forget()
        self.frame_trans.pack_forget()
        self.frame_tts.pack_forget()
        self.frame_ai.pack_forget()

    def open_fortune_window(self):
        # ==========================
        # 🔒 1. 开启独占模式 (暂停歌词、字幕、硬件监控等)
        # ==========================
        controller.set_exclusive(True)

        # ==========================
        # 🖼️ 2. 创建独立弹窗 (Toplevel)
        # ==========================
        fortune_win = tk.Toplevel(self.root)
        fortune_win.title("☯ 赛博·太虚幻境")
        fortune_win.geometry("460x680")
        fortune_win.configure(bg="#1A1A1A")  # 玄色背景
        fortune_win.attributes("-topmost", True)  # 窗口置顶，方便你在 VR 桌面看

        # 初始化算命引擎
        engine = CyberTaoist()

        # ==========================
        # 🎨 3. 绘制道教风格 UI (复用之前的 Demo 代码)
        # ==========================

        # 标题
        tk.Label(fortune_win, text="☯ 赛博·太虚幻境", font=("楷体", 26, "bold"),
                 bg="#1A1A1A", fg="#E0E0E0").pack(pady=(30, 20))

        # 符纸区域
        card_frame = tk.Frame(fortune_win, bg="#212121",
                              highlightbackground="#5D4037", highlightthickness=2, bd=0)
        card_frame.pack(fill="both", expand=True, padx=30, pady=10)

        lbl_result = tk.Label(
            card_frame,
            text="\n\n道法自然\n万物互联\n\n( 请注入灵力起卦 )",
            font=("楷体", 15),
            bg="#212121", fg="#FFD700",
            justify="center", wraplength=360
        )
        lbl_result.pack(fill="both", expand=True, pady=20)

        # 内部函数：执行算命
        def do_divine():
            # 禁用按钮，显示加载
            btn_divine.config(state="disabled", text="☁️ 沟通灵压中...")
            lbl_result.config(text="\n\n☁️ 正在推演天干地支...\n\n连接 VRChat 龙脉...\n\n", fg="#BDBDBD")

            # 延迟显示结果
            fortune_win.after(800, show_result)

        # 内部函数：显示结果并发送 OSC
        def show_result():
            # 1. 获取文案
            result_text = engine.divine()

            # 2. UI 显示
            lbl_result.config(text=result_text, fg="#FFD700")
            btn_divine.config(state="normal", text="🔮 注入灵力 · 问天")

            # 3. 🔥 发送 OSC (关键：priority=True)
            # 只有这里加上 priority=True，才能在独占模式下发出去
            osc_msg = result_text.splitlines()[-1]  # 只发最后一句隐喻，防止字数太多
            # 或者你想发全一点也可以

            controller.send_osc(result_text, True)

            # 按钮

        btn_divine = tk.Button(
            fortune_win, text="🔮 注入灵力 · 问天", command=do_divine,
            font=("楷体", 18, "bold"), width=20, pady=12,
            bg="#B71C1C", fg="#FFFFFF",
            activebackground="#D32F2F", activeforeground="#FFFFFF",
            bd=0, cursor="hand2"
        )
        btn_divine.pack(pady=(20, 10))

        # 状态栏
        tk.Label(fortune_win, text="[独占模式] 其他消息已暂停", font=("Consolas", 9),
                 bg="#1A1A1A", fg="#757575").pack(side="bottom", pady=10)

        # ==========================
        # 🔓 4. 关闭窗口时的回调 (恢复其他功能)
        # ==========================
        def on_close():
            print("正在关闭算命窗口，恢复 OSC 通信...")
            controller.set_exclusive(False)  # 解除锁定
            fortune_win.destroy()  # 销毁窗口

        # 绑定关闭事件 (点击右上角 X 时触发)
        fortune_win.protocol("WM_DELETE_WINDOW", on_close)
    # ------------------------ AI 独立页面 ------------------------
    def setup_ai_page(self):
        top = tk.Frame(self.frame_ai, bg=self.colors["bg"])
        top.pack(fill="x", pady=(0, 8))

        tk.Label(top, text="AI 智能回复", font=self.fonts["h1"], bg=self.colors["bg"], fg=self.colors["text"]).pack(
            side="left")

        self.lbl_ai_status = tk.Label(
            top, text="⚫ 已停止", font=("Microsoft YaHei UI", 10, "bold"), bg=self.colors["bg"], fg=self.colors["muted"]
        )
        self.lbl_ai_status.pack(side="right", padx=10)

        self.btn_stop_ai = tk.Button(top, text="⏹ 停止 & 关闭字幕", command=self.stop_ai_service, state="disabled",
                                     padx=12, pady=5)
        self.style_button(self.btn_stop_ai, self.colors["danger"], "#C23C3C")
        self.btn_stop_ai.pack(side="right", padx=4)

        self.btn_start_ai = tk.Button(top, text="▶ 启动 & 打开字幕", command=self.start_ai_service, padx=12, pady=5)
        self.style_button(self.btn_start_ai, "#2E7D32", "#3B9440")
        self.btn_start_ai.pack(side="right", padx=4)

        card_ai_log, log_body = self.make_card(self.frame_ai, "🤖 思考与对话日志")
        card_ai_log.pack(fill="x", expand=False, pady=(0, 10))

        self.ai_log_area = scrolledtext.ScrolledText(
            log_body,
            bg="#000000",
            fg=self.colors["success"],
            font=self.fonts["mono"],
            bd=0,
            insertbackground=self.colors["accent"],
            height=18
        )
        self.ai_log_area.pack(fill="both", expand=True)
        self.log_to_ai_terminal(">>> 点击“启动”按钮以开启 AI 监听与自动回复。")

    def start_ai_service(self):
        if self.live_caption_bot.running:
            return

        self.btn_start_ai.config(state="disabled", bg="#1B5E20")
        self.btn_stop_ai.config(state="normal", bg=self.colors["danger"])
        self.lbl_ai_status.config(text="🟢 运行中", fg=self.colors["success"])

        self.log_to_ai_terminal(">>> 正在启动 AI 服务及字幕程序...")
        self.live_caption_thread = threading.Thread(target=self.live_caption_bot.run, daemon=True)
        self.live_caption_thread.start()

    def stop_ai_service(self):
        if not self.live_caption_bot.running:
            return

        self.log_to_ai_terminal(">>> 正在停止...")
        self.live_caption_bot.stop()

        self.btn_start_ai.config(state="normal", bg="#2E7D32")
        self.btn_stop_ai.config(state="disabled", bg="#6D2B2B")
        self.lbl_ai_status.config(text="⚫ 已停止", fg=self.colors["muted"])

    def log_to_ai_terminal(self, text):
        def _u():
            self.ai_log_area.insert(tk.END, text + "\n")
            self.ai_log_area.see(tk.END)

        self.root.after(0, _u)

    # ------------------------ 状态页 (已修改) ------------------------
    def setup_status_page(self):
        tk.Label(
            self.frame_status,
            text="生存状态监控",
            font=self.fonts["h1"],
            bg=self.colors["bg"],
            fg=self.colors["text"],
        ).pack(anchor="w", pady=(0, 10))

        card_settings, body = self.make_card(self.frame_status, "⚙️ 功能设置")
        card_settings.pack(fill="x", pady=(0, 12))

        # 1. 刷新频率
        row1 = tk.Frame(body, bg=self.colors["card"])
        row1.pack(fill="x", pady=4)
        tk.Label(row1, text="刷新频率:", bg=self.colors["card"], fg=self.colors["text"]).pack(side="left")
        self.lbl_interval = tk.Label(
            row1,
            text=f"{APP_CONFIG.get('refresh_interval', 1.0)}s",
            bg=self.colors["card"],
            fg=self.colors["accent"],
            width=5,
        )
        self.lbl_interval.pack(side="right")

        def on_scale(val):
            v = round(float(val), 1)
            APP_CONFIG["refresh_interval"] = v
            self.lbl_interval.config(text=f"{v}s")

        ttk.Scale(
            row1,
            from_=0.1,
            to=3.0,
            value=APP_CONFIG.get("refresh_interval", 1.0),
            command=on_scale,
        ).pack(side="right", fill="x", expand=True, padx=10)

        # 2. 复选框
        chk_frame = tk.Frame(body, bg=self.colors["card"])
        chk_frame.pack(fill="x", pady=8)

        def create_chk(parent, text, cfg_key, col, row):
            val = APP_CONFIG.get(cfg_key, False)
            var = tk.BooleanVar(value=val)

            def toggle():
                APP_CONFIG[cfg_key] = var.get()

            cb = tk.Checkbutton(
                parent, text=text, variable=var, command=toggle,
                bg=self.colors["card"], fg="white", selectcolor=self.colors["input_bg"],
                activebackground=self.colors["card"], activeforeground="white"
            )
            cb.grid(column=col, row=row, sticky="w", padx=10, pady=2)
            self._check_vars.append(var)
            return cb

        create_chk(chk_frame, "🕒 时间状态", "show_time_hp", 1, 0)
        create_chk(chk_frame, "🖥️ 当前窗口", "show_process", 2, 0)
        create_chk(chk_frame, "🎵 显示音乐", "show_music", 3, 0)
        create_chk(chk_frame, "📊 硬件信息", "show_hardware", 4, 0)
        create_chk(chk_frame, "💬 歌词同步", "show_lyrics", 5, 0)
        create_chk(chk_frame, "🌤️ 实况天气", "show_weather", 6, 0)

        # 3. 网易云路径
        row3 = tk.Frame(body, bg=self.colors["card"])
        row3.pack(fill="x", pady=6)
        tk.Label(row3, text="网易云路径:", bg=self.colors["card"], fg=self.colors["text"], width=12,
                 anchor="w").pack(side="left")

        self.entry_path = tk.Entry(
            row3,
            bg=self.colors["input_bg"],
            fg="#CCCCCC",
            bd=0,
            insertbackground="white",
            relief="flat",
        )
        self.entry_path.insert(0, APP_CONFIG.get("ncm_path", ""))
        self.entry_path.pack(side="left", fill="x", expand=True, padx=5, ipady=5)

        def choose_path():
            path = filedialog.askopenfilename(title="选择 cloudmusic.exe", filetypes=[("Executable", "*.exe")])
            if path:
                self.entry_path.delete(0, tk.END)
                self.entry_path.insert(0, path)
                APP_CONFIG["ncm_path"] = path
                if self.status_bot.ncm_client:
                    self.status_bot.ncm_client.ncm_path = path

        def manual_launch():
            current_path = self.entry_path.get().strip()
            if current_path:
                APP_CONFIG["ncm_path"] = current_path
                self.status_bot.restart_netease()

        btn_pick = tk.Button(row3, text="📂", padx=5, pady=4, command=choose_path)
        self.style_button(btn_pick, "#444444", "#555555")
        btn_pick.pack(side="left", padx=2)

        btn_launch = tk.Button(row3, text="🚀 重启", padx=8, pady=4, command=manual_launch)
        self.style_button(btn_launch, self.colors["accent"], self.colors["accent_hover"])
        btn_launch.pack(side="left", padx=2)

        # 🔥🔥🔥 4. 视频解析行 (新增) 🔥🔥🔥
        row_video = tk.Frame(body, bg=self.colors["card"])
        row_video.pack(fill="x", pady=6)

        tk.Label(row_video, text="B站视频解析:", bg=self.colors["card"], fg=self.colors["text"], width=12,
                 anchor="w").pack(side="left")

        self.entry_video = tk.Entry(
            row_video,
            bg=self.colors["input_bg"],
            fg="white",
            bd=0,
            insertbackground="white",
            relief="flat",
        )
        self.entry_video.pack(side="left", fill="x", expand=True, padx=5, ipady=5)

        def do_video_parse():
            url = self.entry_video.get().strip()
            if not url:
                messagebox.showwarning("提示", "请先输入视频链接")
                return

            # 视觉反馈：按钮变灰
            btn_parse.config(text="解析中...", state="disabled")

            def _task():
                try:
                    # 调用 proxy_worker 的解析功能
                    link, title = self.proxy_bot.resolve_url(url)

                    if link:
                        pyperclip.copy(link)
                        # 成功反馈
                        self.root.after(0, lambda: btn_parse.config(text="✅ 已复制", bg=self.colors["success"]))
                        # 3秒后恢复按钮
                        self.root.after(3000, lambda: [
                            btn_parse.config(text="🌐 解析", state="normal"),
                            self.style_button(btn_parse, self.colors["accent"], self.colors["accent_hover"])
                        ])
                    else:
                        # 失败反馈
                        self.root.after(0, lambda: [
                            messagebox.showerror("解析失败", "无法解析该链接，请检查链接是否正确或网站是否支持"),
                            btn_parse.config(text="🌐 解析", state="normal")
                        ])
                except Exception as e:
                    self.root.after(0, lambda: [
                        messagebox.showerror("错误", f"发生未知错误: {e}"),
                        btn_parse.config(text="🌐 解析", state="normal")
                    ])

            threading.Thread(target=_task, daemon=True).start()

        btn_parse = tk.Button(row_video, text="🌐 解析", padx=8, pady=4, command=do_video_parse)
        self.style_button(btn_parse, self.colors["accent"], self.colors["accent_hover"])
        btn_parse.pack(side="left", padx=2)

        # 状态显示卡
        card_state, state_body = self.make_card(self.frame_status, "💗 实时状态")
        card_state.pack(fill="both", expand=True)

        self.lbl_status_main = tk.Label(
            state_body,
            text="初始化中...",
            font=("Microsoft YaHei UI", 18, "bold"),
            bg=self.colors["card"],
            fg=self.colors["success"],
            justify="center"
        )
        self.lbl_status_main.pack(expand=True, pady=12)

    def update_status_label(self, text):
        def _u():
            self.lbl_status_main.config(text=text)
            fg = self.colors["warn"] if "扣血" in text else self.colors["success"]
            self.lbl_status_main.config(fg=fg)

        self.root.after(0, _u)

    # ------------------------ 翻译页 ------------------------
    def setup_trans_page(self):
        top = tk.Frame(self.frame_trans, bg=self.colors["bg"])
        top.pack(fill="x", pady=(0, 8))

        tk.Label(top, text="翻译终端", font=self.fonts["h1"], bg=self.colors["bg"], fg=self.colors["text"]).pack(
            side="left")

        self.lbl_trans_status = tk.Label(
            top, text="⚫ 已停止", font=("Microsoft YaHei UI", 10, "bold"), bg=self.colors["bg"], fg=self.colors["muted"]
        )
        self.lbl_trans_status.pack(side="right", padx=10)

        self.btn_stop = tk.Button(top, text="⏹ 停止监听", command=self.stop_translation_service, state="disabled",
                                  padx=12, pady=5)
        self.style_button(self.btn_stop, self.colors["danger"], "#C23C3C")
        self.btn_stop.pack(side="right", padx=4)

        self.btn_start = tk.Button(top, text="▶ 开启监听", command=self.start_translation_service, padx=12, pady=5)
        self.style_button(self.btn_start, "#2E7D32", "#3B9440")
        self.btn_start.pack(side="right", padx=4)

        card_log, log_body = self.make_card(self.frame_trans, "📄 日志")
        card_log.pack(fill="x", expand=False, pady=(0, 10))

        self.log_area = scrolledtext.ScrolledText(
            log_body,
            bg="#000000",
            fg=self.colors["success"],
            font=self.fonts["mono"],
            bd=0,
            insertbackground=self.colors["accent"],
            height=15
        )
        self.log_area.pack(fill="both", expand=True)

        card_input, input_body = self.make_card(self.frame_trans, "✍️ 输入")
        card_input.pack(fill="x")
        input_row = tk.Frame(input_body, bg=self.colors["card"])
        input_row.pack(fill="x")

        self.input_entry = tk.Entry(
            input_row,
            bg=self.colors["input_bg"],
            fg="white",
            font=self.fonts["body"],
            bd=0,
            insertbackground="white",
        )
        self.input_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self.input_entry.bind("<Return>", self.on_send)

        # 语言选择
        langs = list(getattr(self.translator_bot, "lang_map", {}).keys())
        if not langs: langs = ["自动"]

        self.lang_combo = ttk.Combobox(
            input_row,
            values=langs,
            state="readonly",
            width=9,
            style="Modern.TCombobox",
        )
        if langs: self.lang_combo.current(0)
        self.lang_combo.pack(side="left", padx=5)

        self.var_auto_read = tk.BooleanVar(value=False)
        self._check_vars.append(self.var_auto_read)
        tk.Checkbutton(
            input_row,
            text="🔊 朗读",
            variable=self.var_auto_read,
            bg=self.colors["card"],
            fg=self.colors["success"],
            selectcolor=self.colors["input_bg"],
            activebackground=self.colors["card"],
            activeforeground=self.colors["success"],
        ).pack(side="left", padx=6)

        btn_send = tk.Button(input_row, text="发送", command=self.on_send, padx=14, pady=5)
        self.style_button(btn_send, self.colors["accent"], self.colors["accent_hover"])
        btn_send.pack(side="right")

    # ------------------------ TTS页 ------------------------
    def setup_tts_page(self):
        tk.Label(
            self.frame_tts,
            text="语音合成 (Edge-TTS)",
            font=self.fonts["h1"],
            bg=self.colors["bg"],
            fg=self.colors["text"],
        ).pack(anchor="w", pady=(0, 8))

        card_text, text_body = self.make_card(self.frame_tts, "📝 文本输入")
        card_text.pack(fill="x", expand=False, pady=(0, 10))

        tk.Label(
            text_body,
            text="输入要说的话（支持中英混读）:",
            bg=self.colors["card"],
            fg=self.colors["muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.tts_text_area = scrolledtext.ScrolledText(
            text_body,
            bg="#252526",
            fg="white",
            font=("Microsoft YaHei UI", 12),
            bd=0,
            insertbackground="white",
            wrap=tk.WORD,
            height=12
        )
        self.tts_text_area.pack(fill="both", expand=True)

        card_ctrl, ctrl_body = self.make_card(self.frame_tts, "🎛️ 控制")
        card_ctrl.pack(fill="x")
        control_row = tk.Frame(ctrl_body, bg=self.colors["card"])
        control_row.pack(fill="x")

        tk.Label(control_row, text="声线选择:", bg=self.colors["card"], fg="white").pack(side="left")
        self.voice_combo = ttk.Combobox(
            control_row,
            values=list(VOICE_MAP.keys()),
            state="readonly",
            width=25,
            style="Modern.TCombobox",
        )
        self.voice_combo.set(APP_CONFIG.get("tts_voice", "晓晓 (知性女声 - 推荐)"))
        self.voice_combo.pack(side="left", padx=10)

        def on_voice_change(_):
            APP_CONFIG["tts_voice"] = self.voice_combo.get()

        self.voice_combo.bind("<<ComboboxSelected>>", on_voice_change)

        btn_clear = tk.Button(control_row, text="🗑️ 清空", command=lambda: self.tts_text_area.delete("1.0", tk.END),
                              padx=12, pady=5)
        self.style_button(btn_clear, "#444444", "#555555")
        btn_clear.pack(side="left", padx=5)

        btn_stop = tk.Button(control_row, text="⏹ 停止", command=self.do_tts_stop, padx=12, pady=5)
        self.style_button(btn_stop, self.colors["danger"], "#C23C3C")
        btn_stop.pack(side="right", padx=5)

        btn_play = tk.Button(control_row, text="▶ 播放", command=self.do_tts_speak, padx=12, pady=5)
        self.style_button(btn_play, self.colors["accent"], self.colors["accent_hover"])
        btn_play.pack(side="right", padx=5)

    # ------------------------ 业务逻辑 ------------------------
    def do_tts_speak(self):
        text = self.tts_text_area.get("1.0", tk.END).strip()
        voice = self.voice_combo.get()
        if text:
            self.tts_bot.speak(text, voice)

    def do_tts_stop(self):
        self.tts_bot.stop()

    def start_translation_service(self):
        if self.translator_bot.running:
            return

        self.btn_start.config(state="disabled", bg="#1B5E20")
        self.btn_stop.config(state="normal", bg=self.colors["danger"])
        self.lbl_trans_status.config(text="🟢 正在监听", fg=self.colors["success"])
        self.log_to_terminal(">>> 系统正在启动监听服务...")

        self.trans_thread = threading.Thread(target=self.translator_bot.run_listener, daemon=True)
        self.trans_thread.start()

    def stop_translation_service(self):
        if not self.translator_bot.running:
            return

        self.translator_bot.stop()
        self.log_to_terminal(">>> 服务已停止。")

        self.btn_start.config(state="normal", bg="#2E7D32")
        self.btn_stop.config(state="disabled", bg="#6D2B2B")
        self.lbl_trans_status.config(text="⚫ 已停止", fg=self.colors["muted"])

    def log_to_terminal(self, text):
        def _u():
            self.log_area.insert(tk.END, text + "\n")
            self.log_area.see(tk.END)

        self.root.after(0, _u)

    def on_send(self, event=None):
        text = self.input_entry.get().strip()
        target_lang_name = self.lang_combo.get()

        if text:
            self.log_to_terminal(f"正在翻译: {text} -> {target_lang_name}...")

            def _task():
                if hasattr(self.translator_bot, "translate_text"):
                    trans_result, source = self.translator_bot.translate_text(text, target_lang_name)
                    if self.var_auto_read.get():
                        voice_key = AUTO_TTS_MAP.get(target_lang_name)
                        if voice_key:
                            self.log_to_terminal(f"🗣️ 正在朗读 ({target_lang_name}) [隐藏气泡]")
                            self.tts_bot.speak(trans_result, voice_key)
                        else:
                            self.log_to_terminal(f"⚠️ 错误：未找到 {target_lang_name} 的语音包")
                    else:
                        self.log_to_terminal(f"✅ ({source}): {trans_result}")
                        controller.send_osc(trans_result, is_manual=True)
                else:
                    self.log_to_terminal("⚠️ TranslatorWorker 似乎没有 translate_text 方法")

            threading.Thread(target=_task, daemon=True).start()
            self.input_entry.delete(0, tk.END)

    def on_close(self):
        self.live_caption_bot.kill_captions()
        self.status_bot.stop()
        self.translator_bot.stop()
        self.root.destroy()
        os._exit(0)


if __name__ == "__main__":
    VRCSuiteUI().root.mainloop()