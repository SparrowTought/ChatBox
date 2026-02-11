import tkinter as tk
import random
import datetime


# ==========================================
# 核心算法：真·易经逻辑引擎
# ==========================================
class HexagramData:
    def __init__(self, symbol, name, judgment, luck_level, vrc_metaphors):
        self.symbol = symbol  # 符号
        self.name = name  # 卦名
        self.judgment = judgment  # 古文判词
        self.luck_level = luck_level  # 吉凶等级
        self.vrc_metaphors = vrc_metaphors  # VRC 隐喻库


class CyberTaoist:
    def __init__(self):
        # 🔥🔥🔥 核心数据库：卦象与吉凶严格绑定 🔥🔥🔥
        self.database = [
            # --- 上上签 / 大吉 (Level 5) ---
            HexagramData("䷊", "地天泰", "小往大来，吉亨。", 5, [
                "今日服务器与本地网络完美同步，延迟低于 20ms。",
                "所到之处，地图里的人都极其友善，没有炸房哥，只有感人故事。",
                "适合解除所有的屏蔽，拥抱这个真实的世界。",
                "会有你喜欢的人带你去ERP。"
            ]),
            HexagramData("䷹", "兑为泽", "丽泽兑，君子以朋友讲习。", 5, [
                "今日你的麦克风音质极佳，自带混响，开口即是焦点。",
                "爱你的人和被你爱的人今日幸福美满",
                "适合练习外语，去 EN/JP 房畅聊，语言天赋今日点满。",
                "会有特别有趣的人主动找你搭话，开启一段奇妙缘分。"
            ]),
            HexagramData("䷾", "水火既济", "初吉终乱，慎守成。", 5, [
                "Avatar 上传流程行云流水，Build & Publish 一次成功。",
                "事情已完成、局势初定。",
                "困扰许久的 Unity 报错红字，今日将奇迹般地消失。",
                "手中的项目今日适合封包存档，简直是完美的艺术品。"
            ]),
            HexagramData("䷀", "乾为天", "元亨利贞，万物始生。", 5, [
                "显卡体质爆发，80人满房开启 Realtime Light 依然稳如老狗。",
                "今日上传模型必一次过审，骨骼权重自动完美匹配。",
                "你将成为 Public 房的焦点，萌新大佬皆围着你转。",
                "欧皇附体，VRChat Plus 抽奖必中。"
            ]),
            HexagramData("䷍", "火天大有", "火在天上，顺天依时。", 5, [
                "灵感爆棚，今日改 Shader、写代码如有神助。",
                "抽到了雀荷的彩蛋回复。",
                "富婆/富哥将会主动 Invite 你去私房。"
            ]),
            HexagramData("䷌", "天火同人", "同人于野，亨。", 5, [
                "去人多的世界吧！不管是跳舞还是拼酒，融入群体大吉。",
                "今日适合举办 Event 活动，参与人数将爆满。",
                "宜组队跑图，队友个个是人才，说话又好听。"
            ]),

            # --- 中吉 (Level 4) ---
            HexagramData("䷨", "山泽损", "损下益上，其道上行。", 4, [
                "今日宜优化模型面数，减一点面数把，换来更流畅的帧数。",
                "舍弃那些花里胡哨的特效吧，朴素的模型反而更有人缘。",
                "虽然显存占用减少了，但你的 FPS 将获得大幅提升。",
                "适合去帮助萌新，会积累巨大的人缘。"
            ]),
            HexagramData("䷰", "泽火革", "君子以治历明时。", 4, [
                "看腻了现在的样子？今日大宜更换全新的 Avatar 风格。",
                "尝试一种从未去过的地图类型（比如开飞机），将打开新世界的大门。",
                "重装显卡驱动或清理 Cache，会让你的体验焕然一新。",
                "会有你喜欢的人大概会带你去ERP。"
            ]),
            HexagramData("䷴", "风山渐", "女归吉，利贞。", 4, [
                "不要急于求成，Blender 的捏脸技术需要慢慢打磨。",
                "今日适合在 Unity 里慢慢调材质球，慢工出细活。",
                "感情运势如细水长流，多陪陪身边的老朋友。",
                "Trust Rank 经验值正在稳步增长，离 Trusted User 不远了。"
            ]),
            HexagramData("䷞", "泽山咸", "亨，利贞，取女吉。", 4, [
                "今日网线红鸾星动，可能会遇到你的真命天子/天女。",
                "适合双人探险恐怖图，吊桥效应将让感情升温。",
                "宜开麦交流，你的声音今日自带磁性。"
            ]),
            HexagramData("䷆", "地水师", "贞，丈人吉，无咎。", 4, [
                "今日适合带队，作为房主（Instance Owner）将诸事顺遂。",
                "你的气场强大，甚至能镇住炸房的小学生。",
                "宜带萌新，你将成为他们眼中的光。"
            ]),
            HexagramData("䷏", "雷地豫", "雷出地奋，利建侯行师。", 4, [
                "今日适合动起来！全身追踪数据极佳，跳舞吧！",
                "宜听歌，宜蹦迪，音画同步率 100%。"
            ]),

            # --- 中平 (Level 3) ---
            HexagramData("䷁", "坤为地", "厚德载物，顺势而为。", 3, [
                "不要争抢麦克风，今日适合做一个安静的倾听者。",
                "随缘 Join 一个好友，他去哪你去哪，不要自己做决定。",
                "适合在镜子前孤芳自赏，切勿强行社交。"
            ]),
            HexagramData("䷎", "地山谦", "君子以裒多益寡。", 3, [
                "模型越低调 (Performance: Good)，越能获得大家的喜爱。",
                "今日不宜炫技，朴实无华的默认模型最安全。",
                "平平淡淡，就在中文吧挂机看戏即可。"
            ]),
            HexagramData("䷉", "天泽履", "履虎尾，不咥人，亨。", 3, [
                "虽有惊险但无大碍，比如差点掉线但又连上了。",
                "小心说话，不要在公房开黄腔，以免被踢。",
                "会有你喜欢的人可能带你去ERP。"
            ]),
            HexagramData("䷓", "风地观", "观国之光，利用宾于王。", 3, [
                "今日适合做观察者，去无人的世界看风景发呆。",
                "宜游览美术馆类地图，提升审美。",
                "不要参与公房的争吵，在一旁吃瓜即可。"
            ]),
            HexagramData("䷳", "艮为山", "时止则止，时行则行。", 3, [
                "动不如静，今日最适合找个风景好的图，挂机睡觉。",
                "由于 'User is AFK'，你避开了一场无意义的争吵。",
                "不要强行融入圈子，像山一样稳坐在镜子前，自有云彩飘来。",
                "今日宜当一个哑巴 ，用肢体语言交流更有意境。"
            ]),
            HexagramData("䷈", "风天小畜", "密云不雨，自我西郊。", 3, [
                "地图下载速度只有 100KB/s，耐心等待，好饭不怕晚。",
                "你想要的那个插件需要付费，建议先攒攒钱（灵石）。",
                "今日不宜做大项目，适合整理收藏夹。",
                "虽有小 Bug 阻碍，但只要多重启几次 Unity 就能解决。"
            ]),
            HexagramData("䷻", "水泽节", "苦节不可贞。", 3, [
                "今日在公房说话宜开启'降噪'，音量不要太大，以免扰民。",
                "控制你的粒子特效数量，不要让别人的显卡过载。",
                "适度游戏，注意 VR 晕动症，玩一小时记得摘头显休息。",
                "不要去卡地图的 Bug 点，老老实实走路才最安全。"
            ]),

            # --- 小凶 / 下签 (Level 2) ---
            HexagramData("䷂", "水雷屯", "万事草创，动乎险中。", 2, [
                "新开的项目 容易报错，BluePrint ID 可能冲突。",
                "刚上传的模型可能会变成(Missing Shader)。",
                "带萌新会非常累，对方可能是个十万个为什么。"
            ]),
            HexagramData("䷑", "山风蛊", "干父之蛊，有子。", 2, [
                "C盘红了！本地缓存堆积如山，宜立即清理。",
                "工程文件里堆积的旧资源该清理了，否则打包极慢。",
                "以前加的某个好友可能会突然删了你，缘分已尽。"
            ]),
            HexagramData("䷺", "风水涣", "风行水上，涣。", 2, [
                "人心涣散，原本约好的聚会可能会被鸽。",
                "注意力不集中，写代码容易写出 Bug。",
                "网络连接不稳定，声音会断断续续。"
            ]),
            HexagramData("䷲", "震为雷", "震惊百里，不丧匙鬯。", 2, [
                "今日不宜调高耳机音量，恐有熊孩子播放炸麦音频。",
                "可能会误入恐怖地图，心脏骤停。",
                "你的手柄可能会突然失去定位，像被雷劈了一样乱飞。",
                "你喜欢的人不带你去ERP。"
            ]),
            HexagramData("䷸", "巽为风", "君子以申命行事。", 2, [
                "你的摇杆今日可能发生漂移，人物会自动走路。",
                "网络 Ping 值忽高忽低，像风一样捉摸不透。",
                "不要听信公房里的谣言，那是挂哥的陷阱。",
                "可能会遇到非常优柔寡断的队长，换了十个图还没决定玩啥。"
            ]),
            HexagramData("䷿", "火水未济", "君子以慎辨物居方。", 2, [
                "Unity 在进度条 99% 的时候卡住了，心态崩了。",
                "记得按 Ctrl+S！今日极易发生'未保存即崩溃'的惨剧。",
                "你刚做好的动画逻辑是反的，需要推倒重来。",
                "上传的模型变成了 'Error Robot'，需要重新检查 Blueprint ID。"
            ]),

            # --- 大凶 / 下下签 (Level 1) ---
            HexagramData("䷜", "坎为水", "水流而不盈，行险而不失。", 1, [
                "寸步难行。",
                "千万不要玩音游，否则你会想砸手柄。",
                "不宜去人多的房间，必被卡掉线。",
                "检测到服务器灵压波动，建议下线保平安。"
            ]),
            HexagramData("䷕", "山火贲", "君子以明庶政，无敢折狱。", 1, [
                "警惕！今日显卡温度将异常升高。",
                "花里胡哨的 Shader 会导致你的显卡驱动崩溃。",
                "小心那些头像很好看的人，可能是'变声器'诈骗。",
                "切记：不要按那个红色的 Reset 按钮。"
            ]),
            HexagramData("䷝", "离为火", "日月丽乎天。", 1, [
                "今日火气太重，不宜与人争论。",
                "你的 CPU 可能会热到降频。",
                "恐有小人作祟，闭门谢客为上。",
                "你喜欢的人和别人去ERP啦。"
            ]),
            HexagramData("䷖", "山地剥", "不利有攸往。", 1, [
                "显卡显存已爆，贴图开始出现紫色的花屏，此乃硬件渡劫之兆。",
                "千万不要去人多的夜店图，你的帧数将剥落至 5 FPS。",
                "以前兼容的老 Shader 今日突然全红报错，材质丢失。",
                "注意你的账号安全，不要点击陌生人发的链接，恐有盗号之灾。"
            ]),
            HexagramData("䷅", "天水讼", "终凶，讼不可成。", 1, [
                "今日忌口舌！切勿在公房与人对线，必被 Vote Kick。",
                "可能会卷入无聊的圈子瓜（Drama），惹一身骚。",
                "不要评价别人的模型丑，否则会引发一场世界大战。",
                "如果有人挑衅，直接 Block，回嘴就是你输了。"
            ]),
            HexagramData("䷋", "天地否", "不利君子贞，大往小来。", 1, [
                "VRChat 服务器 API 炸了，除了镜子你什么都加载不出来。",
                "你的麦克风今日将遭遇'物理静音'，说了半天没人听见。",
                "尝试 Join 好友时显示 'Instance Full'，被世界拒之门外。",
                "发出的好友申请石沉大海，今日社交运为零，不如睡觉。"
            ]),
        ]

    def divine(self):
        """全自动起卦流程 (紧凑输出版)"""
        hex_data = random.choice(self.database)

        luck_map = {
            5: "上上签", 4: "中吉",
            3: "中平", 2: "下签", 1: "下下签"
        }
        luck_text = luck_map.get(hex_data.luck_level, "未知")
        vrc_advice = random.choice(hex_data.vrc_metaphors)

        # 灵力值
        base_energy = hex_data.luck_level * 20
        energy = max(0, min(100, base_energy + random.randint(-10, 10)))

        # ---------------- 紧凑排版优化 ----------------
        full_text = (
            f"{hex_data.symbol} {hex_data.name} 【{luck_text}】\n"
            f"卦辞：{hex_data.judgment}\n"
            f"💡 赛博指引：\n"
            f"“{vrc_advice}”"
        )
        return full_text


# ==========================================
# 界面逻辑：自适应紧凑型 UI
# ==========================================
class DemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("赛博起卦")
        # 默认大小，但允许调整
        self.root.geometry("400x500")
        self.root.configure(bg="#1A1A1A")

        self.engine = CyberTaoist()
        self.setup_ui()

        # 绑定窗口大小改变事件，实现自适应换行
        self.root.bind('<Configure>', self.on_resize)

    def setup_ui(self):
        # 1. 顶部标题 (紧凑)
        tk.Label(
            self.root, text="☯ 赛博起卦", font=("楷体", 24, "bold"),
            bg="#1A1A1A", fg="#E0E0E0"
        ).pack(pady=(20, 10))

        # 2. 卦象显示区 (使用 pack fill=both 自动填充)
        self.card_frame = tk.Frame(
            self.root, bg="#212121",
            highlightbackground="#5D4037", highlightthickness=2, bd=0
        )
        self.card_frame.pack(fill="both", expand=True, padx=20, pady=5)

        self.lbl_result = tk.Label(
            self.card_frame,
            text="\n道法自然\n万物互联\n( 请注入灵力 )",
            font=("楷体", 14),
            bg="#212121", fg="#FFD700",
            justify="center"
        )
        self.lbl_result.pack(fill="both", expand=True, padx=10, pady=10)

        # 3. 按钮 (紧凑)
        self.btn_divine = tk.Button(
            self.root, text="🔮 问天", command=self.do_divine,
            font=("楷体", 16, "bold"), width=15, pady=8,
            bg="#B71C1C", fg="#FFFFFF",
            activebackground="#D32F2F", activeforeground="#FFFFFF",
            bd=0, cursor="hand2"
        )
        self.btn_divine.pack(pady=(10, 5))

        # 4. 底部
        self.lbl_status = tk.Label(
            self.root, text="System Ready.", font=("Consolas", 8),
            bg="#1A1A1A", fg="#555555"
        )
        self.lbl_status.pack(side="bottom", pady=5)

    def on_resize(self, event):
        """窗口大小改变时，自动调整文字换行宽度"""
        # 减去左右 padding 的宽度
        new_wrap = event.width - 60
        self.lbl_result.config(wraplength=new_wrap)

    def do_divine(self):
        self.btn_divine.config(state="disabled", text="☁️...")
        self.lbl_result.config(text="\n☁️ 推演中...\n", fg="#BDBDBD")
        self.root.after(600, self.show_result)

    def show_result(self):
        result_text = self.engine.divine()
        self.lbl_result.config(text=result_text, fg="#FFD700")
        self.btn_divine.config(state="normal", text="🔮 问天")
        # 打印到控制台模拟 OSC 发送
        print(f"[OSC] {result_text.splitlines()[-1]}")


if __name__ == "__main__":
    root = tk.Tk()
    app = DemoApp(root)
    root.mainloop()