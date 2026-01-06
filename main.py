import sys
import random
import json
from PyQt6.QtWidgets import (QApplication, QLabel, QWidget, QGraphicsDropShadowEffect, 
                             QSystemTrayIcon, QMenu, QStyle, QVBoxLayout, QTextEdit, 
                             QPushButton, QHBoxLayout, QMessageBox, QSpinBox, QComboBox, 
                             QInputDialog, QCheckBox)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QAction, QPainter

def load_config():
    data = {
        "interval_ms": 5000, 
        "show_ghost": True,
        "movement_mode": "jump",
        "text_color_mode": "white",
        "kichiku_mode": False
    }
    try:
        with open("config.json", "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            # 更新已有的键，并接受新键（如果 raw 中有额外的合法配置）
            # 这里我们简单地把 raw 中的所有内容更新到 data 中，
            # 这样可以确保读取到所有保存的设置
            for k, v in raw.items():
                data[k] = v
    except Exception:
        pass
    return data

def save_config(config):
    try:
        with open("config.json", "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"保存配置失败: {e}")

class SettingsPanel(QWidget):
    def __init__(self, ghost_window):
        super().__init__()
        self.ghost_window = ghost_window
        self.setWindowTitle('防拖延设置')
        self.resize(500, 500) # 稍微加大窗口以容纳更多内容
        
        # 布局
        layout = QVBoxLayout()
        
        # 1. 语录编辑区
        layout.addWidget(QLabel("编辑字幕语录 (一行一句):"))
        self.text_edit = QTextEdit()
        # 加载当前语录
        self.text_edit.setPlainText('\n'.join(self.ghost_window.quotes))
        layout.addWidget(self.text_edit)

        # 1.5 迷你模式语录编辑区
        layout.addWidget(QLabel("编辑迷你模式鼓励语 (一行一句):"))
        self.mini_text_edit = QTextEdit()
        # 加载鼓励语录 (这里需要 FloatingControl 的引用，或者直接读取文件)
        # 暂时先从文件读取，如果文件不存在则使用默认
        try:
            with open('encouragements.txt', 'r', encoding='utf-8') as f:
                encouragements = [line.strip() for line in f if line.strip()]
        except:
            encouragements = ["👀 正在监督...", "加油！", "专注！", "别走神！", "你可以的！"]
        self.mini_text_edit.setPlainText('\n'.join(encouragements))
        self.mini_text_edit.setMaximumHeight(100) # 限制高度
        layout.addWidget(self.mini_text_edit)
        
        # 2. 刷新时间设置
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("刷新间隔 (秒):"))
        self.spin_box = QSpinBox()
        self.spin_box.setRange(1, 600) # 1秒到10分钟
        self.spin_box.setValue(int(self.ghost_window.timer.interval() / 1000))
        time_layout.addWidget(self.spin_box)
        layout.addLayout(time_layout)

        # 3. 移动模式设置
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("移动模式:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("瞬间移动", "jump")
        self.mode_combo.addItem("持续移动", "continuous")
        
        # 读取当前移动模式
        current_mode = self.ghost_window.config.get("movement_mode", "jump")
        index = self.mode_combo.findData(current_mode)
        if index >= 0:
            self.mode_combo.setCurrentIndex(index)
            
        mode_layout.addWidget(self.mode_combo)
        layout.addLayout(mode_layout)

        # 4. 字体颜色模式设置
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("字体颜色:"))
        self.color_combo = QComboBox()
        self.color_combo.addItem("纯白", "white")
        self.color_combo.addItem("RGB 幻彩", "rgb")
        
        # 读取当前颜色模式
        current_color = self.ghost_window.config.get("text_color_mode", "white")
        index = self.color_combo.findData(current_color)
        if index >= 0:
            self.color_combo.setCurrentIndex(index)
            
        color_layout.addWidget(self.color_combo)
        layout.addLayout(color_layout)

        # 5. 鬼畜模式设置
        kichiku_layout = QHBoxLayout()
        self.kichiku_check = QCheckBox("🔥 开启鬼畜模式 (Kichiku Mode)")
        self.kichiku_check.setChecked(self.ghost_window.config.get("kichiku_mode", False))
        kichiku_layout.addWidget(self.kichiku_check)
        layout.addLayout(kichiku_layout)

        # 6. 按钮区
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("保存并应用")
        save_btn.clicked.connect(self.save_settings)
        btn_layout.addWidget(save_btn)
        
        # 立即显示按钮 (调试/手动恢复用)
        show_now_btn = QPushButton("立即显示 (取消暂停)")
        show_now_btn.clicked.connect(self.resume_showing)
        btn_layout.addWidget(show_now_btn)
        
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def resume_showing(self):
        # 找到 FloatingControl 并重置
        # 这里需要一种方式访问 FloatingControl，或者通过信号
        # 简单起见，我们假设 main 中会把 float_control 传进来或者设为全局，
        # 但为了解耦，我们可以在 GhostWindow 上挂一个引用，或者使用 QApplication.topLevelWidgets()
        
        # 更好的方式：在 main.py 初始化时把 float_control 赋给 settings_panel
        if hasattr(self, 'float_control'):
            self.float_control.reset_to_normal()
            self.float_control.show()
            self.ghost_window.show()
            QMessageBox.information(self, "提示", "已恢复正常显示！")
        else:
             QMessageBox.warning(self, "错误", "无法找到悬浮窗实例，请重启软件试试。")

    def save_settings(self):
        # 1. 保存语录
        content = self.text_edit.toPlainText()
        new_quotes = [line.strip() for line in content.split('\n') if line.strip()]
        
        if not new_quotes:
            QMessageBox.warning(self, "警告", "字幕语录不能为空！")
            return
            
        # 1.5 保存鼓励语录
        mini_content = self.mini_text_edit.toPlainText()
        new_encouragements = [line.strip() for line in mini_content.split('\n') if line.strip()]
        if not new_encouragements:
             new_encouragements = ["👀 正在监督...", "加油！"] # 至少保留一些
        
        try:
            with open('quotes.txt', 'w', encoding='utf-8') as f:
                f.write(content)
                
            with open('encouragements.txt', 'w', encoding='utf-8') as f:
                f.write(mini_content)
            
            # 更新 GhostWindow
            self.ghost_window.quotes = new_quotes
            self.ghost_window.update_content()
            
            # 更新 FloatingControl 的鼓励语 (如果有引用)
            if hasattr(self, 'float_control'):
                self.float_control.encouragements = new_encouragements
            
            # 更新定时器
            new_interval = self.spin_box.value() * 1000
            self.ghost_window.timer.setInterval(new_interval)
            self.ghost_window.config["interval_ms"] = new_interval
            
            # 更新移动模式
            new_mode = self.mode_combo.currentData()
            self.ghost_window.config["movement_mode"] = new_mode
            self.ghost_window.apply_movement_mode()

            # 更新颜色模式
            new_color_mode = self.color_combo.currentData()
            self.ghost_window.config["text_color_mode"] = new_color_mode
            self.ghost_window.apply_text_style()
            
            # 更新鬼畜模式
            self.ghost_window.config["kichiku_mode"] = self.kichiku_check.isChecked()
            # 重新应用移动模式以生效鬼畜设置
            self.ghost_window.apply_movement_mode()
            
            save_config(self.ghost_window.config)
            
            QMessageBox.information(self, "成功", "设置已保存！")
            self.hide() # 保存后关闭设置窗口
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败: {e}")

    def toggle_ghost_visibility(self):
        if self.ghost_window.isVisible():
            self.ghost_window.hide()
            self.hide_btn.setText("显示字幕")
            self.ghost_window.config["show_ghost"] = False
        else:
            self.ghost_window.show()
            self.hide_btn.setText("隐藏字幕")
            self.ghost_window.config["show_ghost"] = True
        save_config(self.ghost_window.config)

class FloatingControl(QWidget):
    def __init__(self, ghost_window):
        super().__init__()
        self.ghost_window = ghost_window
        
        # 窗口属性：无边框、置顶、工具窗口
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | 
                            Qt.WindowType.WindowStaysOnTopHint | 
                            Qt.WindowType.Tool)
        
        # 半透明背景
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # 主布局
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(10)
        
        # 标签
        self.label = QLabel("🛡️ 正在监督中...")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setObjectName("StatusLabel")
        main_layout.addWidget(self.label)
        
        # 按钮容器
        self.btn_layout = QHBoxLayout()
        self.btn_layout.setSpacing(10)
        
        # 按钮 1: 我已经开始工作了
        self.btn_work = QPushButton("💻 别烦我，在工作")
        self.btn_work.setObjectName("BtnWork")
        self.btn_work.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_work.clicked.connect(self.on_work_clicked)
        self.btn_layout.addWidget(self.btn_work)
        
        # 按钮 2: 再玩一分钟
        self.btn_play = QPushButton("🎮 再玩一分钟")
        self.btn_play.setObjectName("BtnPlay")
        self.btn_play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_play.clicked.connect(self.on_play_clicked)
        self.btn_layout.addWidget(self.btn_play)
        
        main_layout.addLayout(self.btn_layout)
        self.setLayout(main_layout)
        
        # 样式表 (直接应用于自身，移除阴影以保证稳定性)
        self.setStyleSheet("""
            QLabel#StatusLabel {
                color: #E6E6E6;
                font-family: 'Microsoft YaHei', sans-serif;
                font-size: 15px;
                font-weight: bold;
                background-color: transparent; /* 确保标签背景透明 */
            }
            QPushButton {
                border-radius: 6px;
                padding: 8px 12px;
                font-family: 'Microsoft YaHei', sans-serif;
                font-size: 13px;
                font-weight: bold;
                border: none;
            }
            QPushButton#BtnWork {
                background-color: #98C379;
                color: #282C34;
            }
            QPushButton#BtnWork:hover {
                background-color: #BBE39D;
            }
            QPushButton#BtnWork:pressed {
                background-color: #7DA362;
            }
            QPushButton#BtnPlay {
                background-color: #E06C75;
                color: white;
            }
            QPushButton#BtnPlay:hover {
                background-color: #F08D96;
            }
            QPushButton#BtnPlay:pressed {
                background-color: #C04C55;
            }
            /* 确认状态按钮样式 */
            QPushButton#BtnYes {
                background-color: #61AFEF;
                color: white;
            }
            QPushButton#BtnYes:hover {
                background-color: #7CBFFF;
            }
            QPushButton#BtnNo {
                background-color: #E06C75;
                color: white;
            }
        """)
        
        # 移动速度向量
        self.dx = 2
        self.dy = 2
        
        # 鼓励语录
        self.encouragements = []
        self.load_encouragements()
        
        # 迷你模式定时器 (用于轮播鼓励语)
        self.mini_timer = QTimer(self)
        self.mini_timer.timeout.connect(self.update_mini_content)
        
        # 初始位置：右下角
        self.update_position()
        
        # 计时器用于恢复
        self.resume_timer = QTimer(self)
        self.resume_timer.setSingleShot(True)
        self.resume_timer.timeout.connect(self.ask_check_status)

    def load_encouragements(self):
        try:
            with open('encouragements.txt', 'r', encoding='utf-8') as f:
                self.encouragements = [line.strip() for line in f if line.strip()]
        except:
            self.encouragements = [] # 如果没有文件，稍后使用默认值
        
        if not self.encouragements:
            self.encouragements = ["👀 正在监督...", "加油！", "专注！", "别走神！", "你可以的！", "少玩手机！"]

    def update_mini_content(self):
        if self.encouragements:
            text = random.choice(self.encouragements)
            self.label.setText(text)
            self.label.adjustSize()
            # 重新调整大小和位置以保持在左下角
            self.resize(self.label.width() + 40, self.label.height() + 20)
            screen = QApplication.primaryScreen().geometry()
            self.move(20, screen.height() - self.height() - 60)

    def paintEvent(self, event):
        # 手动绘制圆角半透明背景
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(40, 44, 52, 240)) # 深灰蓝半透明
        painter.setPen(QColor(255, 255, 255, 30)) # 淡淡的白边
        rect = self.rect()
        # 留一点边距给边框
        painter.drawRoundedRect(rect.adjusted(1,1,-1,-1), 12, 12)

    def update_position(self):
        screen = QApplication.primaryScreen().geometry()
        # 调整尺寸适应内容
        self.resize(300, 130)
        # 右下角留出一点边距
        self.move(screen.width() - 320, screen.height() - 180)

    def on_work_clicked(self):
        # 暂停字幕
        self.ghost_window.hide()
        
        # 悬浮窗进入“迷你监督模式”
        self.enter_mini_mode()
        
        # 10 分钟后检查状态
        self.resume_timer.start(600000) # 10分钟

    def enter_mini_mode(self):
        # 清空按钮
        while self.btn_layout.count():
            item = self.btn_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        # 改变标签内容和样式
        self.label.setText("👀 正在监督...")
        self.label.setStyleSheet("color: #E6E6E6; font-family: 'Microsoft YaHei', sans-serif; font-size: 14px; font-weight: bold; background-color: transparent;")
        
        # 开启迷你模式定时器 (每 3 秒切换一次)
        self.mini_timer.start(3000)
        
        # 缩小窗口
        self.label.adjustSize()
        self.resize(self.label.width() + 40, 60)
        
        # 移动到左下角
        screen = QApplication.primaryScreen().geometry()
        # 左边距 20，下边距 80 (避开任务栏)
        self.move(20, screen.height() - 120)

    def on_play_clicked(self):
        # 简单反馈
        QMessageBox.information(self, "提醒", "好的，请尽快开始！")

    def ask_check_status(self):
        # 10分钟到了，恢复显示
        self.show()
        # 恢复尺寸和位置
        self.update_position()
        
        self.label.setText("🤔 你在认真学习吗？请诚实作答。")
        
        # 清空旧按钮 (如果是从迷你模式回来的，这里也是需要的)
        while self.btn_layout.count():
            item = self.btn_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        # 新按钮 1: 我在学习
        btn_yes = QPushButton("📚 我在学习")
        btn_yes.setObjectName("BtnYes")
        btn_yes.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_yes.clicked.connect(self.on_yes_clicked)
        self.btn_layout.addWidget(btn_yes)
        
        # 新按钮 2: 我还没有
        btn_no = QPushButton("😫 我还没有，立刻去")
        btn_no.setObjectName("BtnNo")
        btn_no.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_no.clicked.connect(self.on_no_clicked)
        self.btn_layout.addWidget(btn_no)

    def on_yes_clicked(self):
        # 恢复正常监督模式
        self.reset_to_normal()
        self.ghost_window.show()

    def on_no_clicked(self):
        # 恢复正常监督模式，并强制显示字幕
        self.reset_to_normal()
        self.ghost_window.show()
        self.ghost_window.label.setText("🔥 快去工作！！！")

    def reset_to_normal(self):
        # 停止迷你模式定时器
        self.mini_timer.stop()
        
        self.label.setText("🛡️ 正在监督中...")
        self.label.setStyleSheet("color: #E6E6E6; font-family: 'Microsoft YaHei', sans-serif; font-size: 15px; font-weight: bold; background-color: transparent;")
        
        # 清空按钮
        while self.btn_layout.count():
            item = self.btn_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        # 恢复原始按钮
        self.btn_work = QPushButton("💻 别烦我，在工作")
        self.btn_work.setObjectName("BtnWork")
        self.btn_work.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_work.clicked.connect(self.on_work_clicked)
        self.btn_layout.addWidget(self.btn_work)
        
        self.btn_play = QPushButton("🎮 再玩一分钟")
        self.btn_play.setObjectName("BtnPlay")
        self.btn_play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_play.clicked.connect(self.on_play_clicked)
        self.btn_layout.addWidget(self.btn_play)
        
        self.update_position()

class GhostWindow(QWidget):
    def __init__(self):
        super().__init__()
        
        # --- 1. 基础设置 ---
        self.resize(800, 100)
        self.setWindowTitle('防拖延字幕')

        # --- 2. 开启“魔法”属性 ---
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | 
                            Qt.WindowType.WindowStaysOnTopHint | 
                            Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        # --- 3. 界面布局 (UI) ---
        self.label = QLabel("⚠️ 准备开始... ⚠️", self)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.resize(800, 100)
        
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(5)
        shadow.setColor(QColor(0, 0, 0))
        shadow.setOffset(2, 2)
        self.label.setGraphicsEffect(shadow)

        # --- 4. 逻辑初始化 ---
        self.quotes = []
        self.load_quotes()
        
        self.config = load_config()
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_content)
        
        # 移动定时器 (用于持续移动模式)
        self.move_timer = QTimer(self)
        self.move_timer.timeout.connect(self.step_move)
        
        # RGB 变色定时器
        self.hue = 0
        self.rgb_timer = QTimer(self)
        self.rgb_timer.timeout.connect(self.update_rgb_color)
        
        # 移动速度向量
        self.dx = 2
        self.dy = 2
        
        # 初始化定时器和模式
        interval = self.config.get("interval_ms", 5000)
        if not isinstance(interval, int) or interval <= 0:
            interval = 5000
        self.timer.setInterval(interval)
        self.timer.start()
        
        self.apply_movement_mode()
        self.apply_text_style()
        
        self.update_content()

    def apply_text_style(self):
        mode = self.config.get("text_color_mode", "white")
        if mode == "rgb":
            self.rgb_timer.start(50) # 50ms 更新一次颜色
        else:
            self.rgb_timer.stop()
            self.label.setStyleSheet("color: white; font-weight: bold; font-size: 40px; font-family: 'Microsoft YaHei';")

    def update_rgb_color(self):
        # 简单的 HSV 颜色循环
        self.hue = (self.hue + 5) % 360
        color = QColor.fromHsv(self.hue, 255, 255)
        
        # 获取当前字体大小（可能是鬼畜模式下随机变化的）
        current_size = 40
        current_style = self.label.styleSheet()
        if "font-size:" in current_style:
            try:
                # 提取 font-size: 40px 中的 40
                parts = current_style.split(';')
                for p in parts:
                    if "font-size:" in p:
                        size_str = p.split(':')[1].replace('px', '').strip()
                        current_size = int(size_str)
                        break
            except:
                pass

        # 保持字体样式，只更新颜色
        self.label.setStyleSheet(f"color: {color.name()}; font-weight: bold; font-size: {current_size}px; font-family: 'Microsoft YaHei';")

    def apply_movement_mode(self):
        mode = self.config.get("movement_mode", "jump")
        is_kichiku = self.config.get("kichiku_mode", False)
        
        if mode == "continuous":
            # 持续移动模式：开启高频定时器，约 60fps
            self.move_timer.start(16)
        else:
            # 瞬间移动模式：关闭移动定时器
            self.move_timer.stop()
            
        # 如果不是鬼畜模式，确保定时器恢复正常
        if not is_kichiku:
             # 恢复字体大小
             if self.config.get("text_color_mode", "white") == "white":
                self.label.setStyleSheet("color: white; font-weight: bold; font-size: 40px; font-family: 'Microsoft YaHei';")
             else:
                # 保持 RGB 模式但恢复字体大小
                pass # update_rgb_color 会处理

             # 恢复正常刷新间隔
             interval = self.config.get("interval_ms", 5000)
             if self.timer.interval() != interval:
                 self.timer.setInterval(interval)

    def step_move(self):
        is_kichiku = self.config.get("kichiku_mode", False)
        
        if is_kichiku:
            # 鬼畜持续移动：随机变速 + 随机变大变小
            # 随机改变速度
            if random.random() < 0.1: # 10% 概率改变速度
                self.dx = random.choice([-10, -8, -5, 5, 8, 10])
                self.dy = random.choice([-10, -8, -5, 5, 8, 10])
            
            # 随机改变字体大小 (30px - 60px)
            if random.random() < 0.3: # 30% 概率改变大小
                new_size = random.randint(30, 80)
                # 获取当前颜色
                current_style = self.label.styleSheet()
                color_part = "color: white;" # 默认
                if "color:" in current_style:
                    parts = current_style.split(';')
                    for p in parts:
                        if "color:" in p:
                            color_part = p
                            break
                
                self.label.setStyleSheet(f"{color_part}; font-weight: bold; font-size: {new_size}px; font-family: 'Microsoft YaHei';")
                
                # 动态调整窗口大小以防止字体截断
                self.label.adjustSize()
                self.resize(self.label.width() + 40, self.label.height() + 40)
                
        else:
            # 正常移动速度
            if abs(self.dx) > 2: self.dx = 2 if self.dx > 0 else -2
            if abs(self.dy) > 2: self.dy = 2 if self.dy > 0 else -2
        
        # 持续移动逻辑
        current_pos = self.pos()
        new_x = current_pos.x() + self.dx
        new_y = current_pos.y() + self.dy
        
        # 屏幕边界检测
        screen = QApplication.primaryScreen()
        if not screen: return
        screen_rect = screen.geometry()
        
        # 碰到左右边界反弹
        if new_x <= 0:
            new_x = 0
            self.dx = abs(self.dx)
        elif new_x + self.width() >= screen_rect.width():
            new_x = screen_rect.width() - self.width()
            self.dx = -abs(self.dx)
            
        # 碰到上下边界反弹
        if new_y <= 0:
            new_y = 0
            self.dy = abs(self.dy)
        elif new_y + self.height() >= screen_rect.height():
            new_y = screen_rect.height() - self.height()
            self.dy = -abs(self.dy)
            
        self.move(new_x, new_y)

    def load_quotes(self):
        try:
            with open('quotes.txt', 'r', encoding='utf-8') as f:
                self.quotes = [line.strip() for line in f if line.strip()]
            if not self.quotes:
                self.quotes = ["立刻开始工作！"]
        except Exception as e:
            print(f"读取语录失败: {e}")
            self.quotes = ["立刻开始工作！", "别偷懒！", "专注当下！"]

    def update_content(self):
        if not self.quotes:
            return

        text = random.choice(self.quotes)
        self.label.setText(text)
        
        # 调整大小以适应文本
        self.label.adjustSize()
        self.resize(self.label.width() + 40, self.label.height() + 40)

        # 鬼畜模式检查 (针对瞬间移动模式)
        if self.config.get("kichiku_mode", False) and self.config.get("movement_mode", "jump") == "jump":
            # 随机短间隔 (50ms - 400ms)
            random_interval = random.randint(50, 400)
            self.timer.setInterval(random_interval)
        
        # 只有在“瞬间移动”模式下，才在刷新内容时改变位置
        # 在“持续移动”模式下，位置由 move_timer 控制
        if self.config.get("movement_mode", "jump") == "jump":
            screen = QApplication.primaryScreen()
            if screen:
                screen_geometry = screen.geometry()
                screen_width = screen_geometry.width()
                screen_height = screen_geometry.height()
            else:
                screen_width = 1920
                screen_height = 1080

            win_width = self.width()
            win_height = self.height()

            max_x = max(0, screen_width - win_width)
            x = random.randint(0, max_x)

            pos_choice = random.choice(['top', 'middle', 'bottom'])
            if pos_choice == 'top':
                y = random.randint(int(screen_height * 0.1), int(screen_height * 0.3))
            elif pos_choice == 'middle':
                y = random.randint(int(screen_height * 0.4), int(screen_height * 0.6))
            else:
                y = random.randint(int(screen_height * 0.7), int(screen_height * 0.9))

            self.move(x, y)

if __name__ == '__main__':
    print("Starting app...")
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    print("Creating GhostWindow...")
    window = GhostWindow()
    if window.config.get("show_ghost", True):
        print("Showing GhostWindow...")
        window.show()
    else:
        print("GhostWindow hidden by config.")
    
    # --- 创建设置面板 ---
    print("Creating SettingsPanel...")
    settings_panel = SettingsPanel(window)

    # --- 创建右下角悬浮窗 ---
    print("Creating FloatingControl...")
    float_control = FloatingControl(window)
    float_control.show()
    print("FloatingControl shown.")
    
    # 将悬浮窗实例传递给设置面板，以便“立即显示”功能使用
    settings_panel.float_control = float_control

    # --- 系统托盘逻辑 ---
    print("Setting up Tray...")
    tray_icon = QSystemTrayIcon(app)
    tray_icon.setIcon(app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon))
    
    # 定义托盘点击事件处理
    def on_tray_activated(reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            # 左键单击 (Trigger)，显示/隐藏设置面板
            if settings_panel.isVisible():
                settings_panel.hide()
            else:
                settings_panel.show()
                settings_panel.activateWindow()

    tray_icon.activated.connect(on_tray_activated)

    # 右键菜单
    tray_menu = QMenu()
    
    open_settings_action = QAction("设置 (Settings)", app)
    open_settings_action.triggered.connect(settings_panel.show)
    tray_menu.addAction(open_settings_action)
    
    tray_menu.addSeparator()

    quit_action = QAction("退出 (Exit)", app)
    
    def confirm_quit():
        text, ok = QInputDialog.getText(None, "退出确认", "请输入“我确定要关闭”以退出软件：")
        if ok:
            if text == "我确定要关闭":
                app.quit()
            else:
                QMessageBox.warning(None, "错误", "输入不正确，无法退出！")
    
    quit_action.triggered.connect(confirm_quit)
    tray_menu.addAction(quit_action)
    
    tray_icon.setContextMenu(tray_menu)
    tray_icon.show()
    
    print("Entering event loop...")
    sys.exit(app.exec())
