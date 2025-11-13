import sys

git_version="21de6295ba1e1ee8ec16bd8e946ba0325f856971"
if len(sys.argv)>=2 and (sys.argv[1]=="version" or sys.argv[1]=="-v"):
    print(git_version)
    exit(0)


import os
import random
import shutil
import subprocess
import tkinter as tk
from tkinter import Tk, ttk, filedialog, messagebox, Text, END

from util import *

# 在文件开头导入PIL库
from PIL import Image, ImageTk

class DriverUI:
    def __init__(self,root):
        self.root = root
        self.root.title("视频剪辑工具")
        self.root.geometry("770x400")
        self.root.resizable(True, True)
        self.input_path = tk.StringVar()
        self.cfg=readConfig()

        self.create_widgets()

    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="输入视频:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.input_path, width=50).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(main_frame, text="浏览", command=self.browse_input).grid(row=0, column=2, padx=5, pady=5)
        ttk.Button(main_frame, text="开始", command=self.start_process).grid(row=0, column=3, padx=5, pady=5)
        # 添加新按钮，用于打开弹出页面
        ttk.Button(main_frame, text="设置", command=self.open_settings_window).grid(row=0, column=4, padx=5, pady=5)

        # # 状态显示区域
        ttk.Label(main_frame, text="处理状态:").grid(row=1, column=0, sticky=tk.NW, pady=5)
        self.status_text = Text(main_frame, height=24, width=70, wrap=tk.WORD)
        self.status_text.config(state=tk.DISABLED)
        self.status_text.grid(row=1, column=1, columnspan=1, padx=5, pady=5,sticky=tk.EW)
        scrollbar = ttk.Scrollbar(main_frame, command=self.status_text.yview)
        scrollbar.grid(row=1, column=3, sticky=tk.NS)
        self.status_text.config(yscrollcommand=scrollbar.set)

        msg=\
'''目前只测试过单打视频，拍摄的视频尽量保持边线完整，视角不要过低，拍摄过程中请保持摄像头位置不要改变。镜头前不要有太多闲杂人等经过造成视角遮挡。
先点击浏览，选择要剪辑的视频，然后点击开始。程序会自动执行，然后生成一个压缩包。
目前由于算法保密，请将压缩包发送给我，服务器剪辑后会发送clips.out给你，放到output文件夹对应的视频目录下，然后运行video_cutter.exe，即可进行片段查看、调整、生成剪辑后的视频等操作。

'''
        self.log(msg)

    def start_process(self):
        video=self.input_path.get()
        self.log(f"开始处理{video}")
        _, item = os.path.split(video)
        self.output_dir=os.path.join("output",item)
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

        court_pos_path = os.path.join(self.output_dir, "court_pos.txt")
        if not os.path.exists(court_pos_path):
            self.court_frame(video)
            if not self.detect_court(item):
                return
        else:
            self.log("court_pos.txt已存在，跳过court frame提取")

        self.skeleton_extract(video)

        if os.path.exists("analyze_pose.py") or os.path.exists("analyze_pose.exe"):
            self.analyze_pose(video)
        else:
            self.invoke_client(video)
        self.log("分析完成，请执行video_cutter.exe，并查看output文件夹下的clips.out")

    def analyze_pose(self,video):
        self.log("开始分析骨架")
        if os.path.exists("analyze_pose.exe"):
            cmd=[
                "analyze_pose.exe",
                video
            ]
        else:
            cmd = [
                "python",
                "analyze_pose.py",
                video
            ]
        subprocess.Popen(cmd).wait()

        if os.path.exists("cut_video.exe"):
            cmd=[
                "cut_video.exe",
                video
            ]
        else:
            cmd = [
                "python",
                "cut_video.py",
                video
            ]
        subprocess.Popen(cmd).wait()

    def log(self, message):# 调用log显示的信息不会立刻显示，这是为什么啊？
        """在状态区域显示消息"""
        self.status_text.config(state=tk.NORMAL)
        self.status_text.insert(END, message + "\n")
        self.status_text.see(END)  # 滚动到底部
        self.status_text.config(state=tk.DISABLED)
        self.status_text.update_idletasks()

    def invoke_client(self,video):
        self.log("开始远程分析")
        if os.path.exists("client.exe"):
            cmd=[
                "client.exe",
                video
            ]
        else:
            cmd = [
                "python",
                "client.py",
                video
            ]
        subprocess.Popen(cmd).wait()

    def detect_court(self,item):
        cmd=["./detect_court.exe", item]
        p=subprocess.Popen(cmd)
        p.wait()
        court_output = os.path.join(self.output_dir,"court_frames","court.jpg")
        subprocess.Popen(["start", court_output],shell=True)
        result = messagebox.askyesno("选择", "请查看场地边线是否检测准确。是否继续？")
        if not result:
            p=subprocess.Popen(["./detect_court.exe", item, "--single_frame"])
            p.wait()
            subprocess.Popen(["start", court_output],shell=True)
            result = messagebox.askyesno("选择", "请查看场地边线是否检测准确。是否继续？")
        if not result:
            self.log("场地检测失败，请手动修改court_pos.txt为正确的场地边线位置")
            return False
        return True

    def skeleton_extract(self, video):
        self.log("开始提取骨架")
        if os.path.exists("skeleton_extract.exe"):
            cmd=[
                "skeleton_extract.exe",
                video
            ]
        else:
            cmd = [
                "python",
                "skeleton_extract.py",
                video
            ]
        subprocess.Popen(cmd).wait()

    def browse_input(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("视频文件", "*.mp4;*.avi;*.mov;*.mkv;*.flv")],
            title="选择输入视频"
        )
        if file_path:
            self.input_path.set(file_path)
            input_dir, input_name = os.path.split(file_path)

    def court_frame(self, video_path):
        self.log("开始提取court frame")
        if os.path.exists("court_frame.exe"):
            cmd=[
                "court_frame.exe",
                video_path
            ]
        else:
            cmd = [
                "python",
                "court_frame.py",
                video_path
            ]
        subprocess.run(cmd, capture_output=True, text=True)

    # 修改open_settings_window方法，添加图片显示功能
    def open_settings_window(self):
        # 创建新窗口
        settings_window = tk.Toplevel(self.root)
        settings_window.title("设置")
        # 稍微增大窗口尺寸以容纳图片
        settings_window.geometry("600x400")
        settings_window.resizable(False, False)
        
        # 设置窗口在父窗口中央
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # 创建设置窗口的内容
        frame = ttk.Frame(settings_window, padding="10")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # 添加设置项示例
        ttk.Label(frame, text="参数设置", font=("SimHei", 12)).pack(pady=10)
        
        # 添加图片显示区域
        ttk.Label(frame, text="示例图片:").pack(anchor=tk.W, pady=5)
        
        # 创建一个Frame来放置图片
        image_frame = ttk.Frame(frame)
        image_frame.pack(pady=10)
        
        try:
            # 加载并显示图片
            # 这里需要提供实际的图片路径
            # 可以替换为你想要显示的图片路径
            image_path = "path_to_your_image.jpg"  # 修改为实际图片路径
            
            # 打开图片并调整大小以适合窗口
            image = Image.open(image_path)
            # 调整图片大小，保持比例
            image.thumbnail((400, 200))
            
            # 将PIL图片转换为tkinter可用的图片对象
            photo = ImageTk.PhotoImage(image)
            
            # 创建标签并显示图片
            image_label = ttk.Label(image_frame, image=photo)
            image_label.image = photo  # 保持引用，防止被垃圾回收
            image_label.pack()
            
        except Exception as e:
            # 如果图片加载失败，显示错误信息
            error_label = ttk.Label(image_frame, text=f"无法加载图片: {str(e)}")
            error_label.pack()
        
        # 示例设置项1
        ttk.Label(frame, text="阈值设置:").pack(anchor=tk.W, pady=5)
        threshold_var = tk.DoubleVar(value=0.5)
        ttk.Scale(frame, from_=0.1, to=1.0, variable=threshold_var, orient=tk.HORIZONTAL, length=300).pack(anchor=tk.W)
        
        # 示例设置项2
        ttk.Label(frame, text="处理模式:").pack(anchor=tk.W, pady=5)
        mode_var = tk.StringVar(value="快速模式")
        mode_frame = ttk.Frame(frame)
        mode_frame.pack(anchor=tk.W)
        ttk.Radiobutton(mode_frame, text="快速模式", variable=mode_var, value="快速模式").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(mode_frame, text="精确模式", variable=mode_var, value="精确模式").pack(side=tk.LEFT, padx=5)
        
        # 确认按钮
        def apply_settings():
            # 这里可以添加应用设置的逻辑
            self.log(f"应用设置: 阈值={threshold_var.get()}, 模式={mode_var.get()}")
            settings_window.destroy()
            
        button_frame = ttk.Frame(frame)
        button_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=10)
        ttk.Button(button_frame, text="确认", command=apply_settings).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=settings_window.destroy).pack(side=tk.RIGHT, padx=5)

if __name__=="__main__":
    root = Tk()
    app = DriverUI(root)
    root.mainloop()