import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import time
import webbrowser
import requests
import pyautogui
import random
import pystray
from PIL import Image, ImageDraw
import sys

# ================= 配置区域 =================
LOGIN_URL = "http://10.1.1.131/"
CHECK_INTERVAL = 10

# ================= 配色方案 (清爽蓝白) =================
COLOR_BG = "#F5F7FA"  # 极浅灰背景
COLOR_WHITE = "#FFFFFF"  # 白色
COLOR_PRIMARY = "#3D5AFE"  # 靛蓝 (主按钮)
COLOR_DANGER = "#FF5252"  # 红色 (停止按钮)
COLOR_WARNING = "#FFAB40"  # 橙色 (设置按钮)
COLOR_TEXT = "#2c3e50"  # 深色文字
COLOR_SUBTEXT = "#95a5a6"  # 浅色文字

FONT_STD = ("Microsoft YaHei UI", 9)
FONT_BOLD = ("Microsoft YaHei UI", 9, "bold")
FONT_BIG = ("Microsoft YaHei UI", 12, "bold")


class AutoClickerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("BUCEA校园网助手")
        # --- 修改点：窗口变小了 ---
        self.root.geometry("320x360")
        self.root.configure(bg=COLOR_BG)
        # 禁止调整大小，保持精致感
        self.root.resizable(False, False)

        self.root.protocol('WM_DELETE_WINDOW', self.on_close_attempt)

        self.is_running = False
        self.tray_icon = None
        self.click_x = None
        self.click_y = None

        self.setup_ui()

    def setup_ui(self):
        # 1. 状态卡片区 (白色圆角背景模拟)
        card_frame = tk.Frame(self.root, bg=COLOR_WHITE, padx=10, pady=10)
        card_frame.pack(fill="x", padx=10, pady=10)

        # 状态标题
        self.status_label = tk.Label(card_frame, text="● 等待启动", font=FONT_BIG,
                                     bg=COLOR_WHITE, fg="#B0BEC5")
        self.status_label.pack(anchor="center", pady=(0, 5))

        # 坐标显示
        self.coord_label = tk.Label(card_frame, text="坐标: 未设置", font=FONT_STD,
                                    bg=COLOR_WHITE, fg=COLOR_SUBTEXT)
        self.coord_label.pack(anchor="center")

        # 2. 日志区 (更紧凑)
        log_frame = tk.Frame(self.root, bg=COLOR_BG)
        log_frame.pack(fill="both", expand=True, padx=10, pady=0)

        tk.Label(log_frame, text="运行日志:", font=FONT_BOLD, bg=COLOR_BG, fg=COLOR_TEXT).pack(anchor="w")

        self.log_area = scrolledtext.ScrolledText(log_frame, width=30, height=5,
                                                  font=("Consolas", 8), relief="flat", padx=5, pady=5)
        self.log_area.pack(fill="both", expand=True, pady=5)
        self.log_area.config(state='disabled')

        # 3. 按钮区 (底部并排)
        btn_frame = tk.Frame(self.root, bg=COLOR_BG)
        btn_frame.pack(fill="x", padx=10, pady=15)

        # 按钮1：设置坐标
        self.set_btn = tk.Button(btn_frame, text="设置坐标", font=FONT_BOLD,
                                 bg=COLOR_WARNING, fg="white", activebackground="#FF9100", activeforeground="white",
                                 relief="flat", cursor="hand2", height=2, command=self.set_coordinates)
        self.set_btn.pack(side="left", fill="x", expand=True, padx=(0, 5))

        # 按钮2：开始/停止 (多功能按钮)
        self.toggle_btn = tk.Button(btn_frame, text="开始监控", font=FONT_BOLD,
                                    bg=COLOR_PRIMARY, fg="white", activebackground="#304FFE", activeforeground="white",
                                    relief="flat", cursor="hand2", height=2, command=self.toggle_monitoring)
        self.toggle_btn.pack(side="left", fill="x", expand=True, padx=(5, 0))
        # 初始未设置坐标时禁用
        self.toggle_btn.config(state="disabled", bg="#CFD8DC")

        # ================= 逻辑区 =================

    def log(self, message):
        timestamp = time.strftime("%H:%M:%S")
        self.root.after(0, self._append_log, f"[{timestamp}] {message}\n")

    def _append_log(self, text):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, text)
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')

    def update_status(self, text, color):
        self.root.after(0, lambda: self.status_label.config(text=f"● {text}", fg=color))

    def set_coordinates(self):
        messagebox.showinfo("提示", "点击确定后 5 秒内，\n请将鼠标悬停在【登录按钮】上不动！")

        for i in range(5, 0, -1):
            self.update_status(f"定位中 {i}...", COLOR_WARNING)
            self.root.update()
            time.sleep(1)

        x, y = pyautogui.position()
        self.click_x, self.click_y = x, y

        self.coord_label.config(text=f"坐标: ({x}, {y})")
        self.log(f"坐标已锁定: {x},{y}")
        self.update_status("就绪", COLOR_SUBTEXT)

        # 激活开始按钮
        self.toggle_btn.config(state="normal", bg=COLOR_PRIMARY)

    def toggle_monitoring(self):
        """核心：根据当前状态切换 开始/停止"""
        if not self.is_running:
            # === 执行开始 ===
            self.is_running = True

            # 变身为停止按钮
            self.toggle_btn.config(text="停止监控", bg=COLOR_DANGER, activebackground="#D32F2F")
            self.set_btn.config(state="disabled", bg="#CFD8DC")  # 禁用设置

            threading.Thread(target=self.monitor_loop, daemon=True).start()
        else:
            # === 执行停止 ===
            self.stop_monitoring_logic()

    def stop_monitoring_logic(self):
        self.is_running = False
        self.log("正在停止...")

        # 变回开始按钮
        self.toggle_btn.config(text="开始监控", bg=COLOR_PRIMARY, activebackground="#304FFE")
        self.set_btn.config(state="normal", bg=COLOR_WARNING)

        self.update_status("已停止", "#9E9E9E")
        self.log("监控已结束")

    def check_internet(self):
        try:
            requests.get("https://www.baidu.com", timeout=3)
            return True
        except:
            return False

    def perform_login(self):
        self.log("尝试登录...")
        webbrowser.open(LOGIN_URL)
        time.sleep(5)  # 等网页加载

        if self.click_x and self.click_y:
            try:
                # 拟人移动
                curr_x, curr_y = pyautogui.position()
                dur = random.uniform(0.5, 1.2)
                pyautogui.moveTo(self.click_x, self.click_y, duration=dur, tween=pyautogui.easeOutQuad)
                time.sleep(0.3)
                pyautogui.click()
                self.log("点击完成")
            except:
                self.log("移动被打断")
        else:
            self.log("坐标失效")

    def monitor_loop(self):
        self.log("开始监控...")
        while self.is_running:
            if self.check_internet():
                self.update_status("在线", "#4CAF50")  # 绿
            else:
                self.update_status("离线", COLOR_DANGER)  # 红
                self.log("断网，重连中...")
                self.perform_login()

                # 点击后稍微等一下再测
                time.sleep(5)
                if self.check_internet():
                    self.log("重连成功!")
                else:
                    self.log("重连未生效")

            # 倒计时 (支持秒级中断)
            for _ in range(CHECK_INTERVAL):
                if not self.is_running: return
                time.sleep(1)

    # ================= 托盘与退出 =================

    def on_close_attempt(self):
        # 简化版退出询问
        dialog = tk.Toplevel(self.root)
        dialog.title("")
        dialog.geometry("260x100")
        dialog.configure(bg=COLOR_WHITE)
        dialog.resizable(False, False)

        # 居中
        x = self.root.winfo_x() + 30
        y = self.root.winfo_y() + 100
        dialog.geometry(f"+{x}+{y}")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="是否保持后台运行？", font=FONT_BOLD, bg=COLOR_WHITE).pack(pady=15)

        btn_box = tk.Frame(dialog, bg=COLOR_WHITE)
        btn_box.pack()

        def to_tray():
            dialog.destroy()
            self.root.withdraw()
            self.create_tray()

        def close_app():
            dialog.destroy()
            self.is_running = False
            if self.tray_icon: self.tray_icon.stop()
            self.root.quit()
            sys.exit()

        tk.Button(btn_box, text="后台运行", command=to_tray, bg=COLOR_PRIMARY, fg="white", relief="flat").pack(
            side="left", padx=10)
        tk.Button(btn_box, text="彻底退出", command=close_app, bg=COLOR_DANGER, fg="white", relief="flat").pack(
            side="left", padx=10)

    def create_tray(self):
        image = Image.new('RGB', (64, 64), color=(61, 90, 254))
        draw = ImageDraw.Draw(image)
        draw.rectangle([20, 20, 44, 44], fill="white")

        menu = (pystray.MenuItem('显示', self.show_window),
                pystray.MenuItem('退出', lambda: self.root.quit()))

        self.tray_icon = pystray.Icon("LoginHelper", image, "校园网助手", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def show_window(self, icon=None, item=None):
        if self.tray_icon: self.tray_icon.stop()
        self.root.after(0, self.root.deiconify)


if __name__ == '__main__':
    root = tk.Tk()
    try:  # 高分屏适配
        from ctypes import windll

        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass
    app = AutoClickerApp(root)
    root.mainloop()