import os.path
import shutil
import sys
import bisect
import time

import tkinter as tk
from tkinter import Tk, ttk, filedialog, messagebox, Text, END

from moviepy.editor import VideoFileClip
from util import *

cfg=readConfig()

clips=[]
cutouts=[]
clip=None

scores_n=[]
scores_f=[]
scores_raw=[]

def genScores():
    global scores_n,scores_f
    scores_n.clear()
    scores_f.clear()
    score_near=0
    score_far=0
    for i in scores_raw:
        scores_n.append(score_near)
        scores_f.append(score_far)
        score_near+=i[0]
        score_far+=i[1]

def saveScores():
    with open(fr"{output_dir}\scores.txt", "w") as f:
        for i in scores_raw:
            f.write(f"{i[0]}\t{i[1]}\n")

def readScore():
    global scores_raw, scores_n, scores_f
    scores_raw.clear()
    scores_raw=[[0,0] for i in range(len(clips))]
    if not os.path.exists(fr"{output_dir}\scores.txt"):
        return

    scores_n=[]
    scores_f=[]
    with open(fr"{output_dir}\scores.txt", "r") as f:
        lines=f.readlines()
    lines=lines[:len(clips)]
    for i,line in enumerate(lines):
        sc=[0,0]
        l=line.split()
        if line[0].isdigit():
            sc[0]=int(l[0])
            if len(l)>1:
                sc[1]=int(l[1])
        else:
            sc[1]=int(l[0])
        scores_raw[i]=sc
    genScores()

def initPath():
    global video_path, clip,clips,app,output_dir
    clips.clear()
    clip = VideoFileClip(video_path)
    project_name=os.path.basename(video_path)
    output_dir=fr"output\{project_name}"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        input("请将生成的clips.out放入对应的output文件夹，然后按回车")
        os.makedirs(fr"{output_dir}/clips")
    try :
        clips=readData(fr"{output_dir}\{cfg["clips_result_storage"]}")
    except:
        print("clips.out not found")
    genCutouts()

    readScore()

video_path=fr""
def readLastProcessedVideo():
    global video_path
    if os.path.exists("last_processed_video.txt"):
        with open("last_processed_video.txt", "r") as file:
            video_path = file.read().strip()
        initPath()

output_dir=""

import subprocess

import signal

interrupted = False

def handle_interrupt(signum, frame):
    global interrupted
    interrupted = True

signal.signal(signal.SIGINT, handle_interrupt)

picture_scale=1.5 #启动播放器时的缩放比例
try:
    with open("ffplay_scale_size.txt") as f:
        picture_scale=float(f.read().strip())
except:
    pass
last_clip_ind=-1

last_save_time=time.time()

def displayContinuous(from_ind=0):
    global interrupted
    interrupted = False  # 重置中断标志
    for ind in range(from_ind,len(clips)):
        if interrupted:
            print("已退出连续播放循环")
            return
        info=f"clip ind {ind} time {clips[ind][0]} - {clips[ind][1]} "
        print(info)
        cmd = [
            "ffplay",
            "-ss", str(clips[ind][0]),         # 开始时间（秒）
            "-t", str(clips[ind][1]-clips[ind][0]),           # 结束时间（秒）
            "-window_title", info,
            "-autoexit",
            # "-stats",
            "-seek_interval", "1",
            "-vf", r"drawtext=text='%{pts\:hms}':x=10:y=h-30:fontsize=24:fontcolor=white,drawtext=text='%{pts}':x=10:y=h-60:fontsize=24:fontcolor=white",
            "-top","50","-left","0",
            video_path
        ]
        if picture_scale!=1:
            widthVideo, heightVideo = clip.size
            cmd[-1:-1]=["-x",str(int(widthVideo*picture_scale)),
                        "-y",str(int(heightVideo*picture_scale))]
        # print(cmd)
        # 执行命令
        result = subprocess.run(cmd, capture_output=False, text=True)

def displayClip(ind):
    if ind >len(clips):
        print("index out of range")
        return
    info=f"clip ind {ind} time {clips[ind][0]} - {clips[ind][1]} len {clips[ind][1]-clips[ind][0]}"
    print(info)
    global last_clip_ind,scores
    last_clip_ind=ind

    score=""
    if len(scores_n)>ind:
        score=fr"{scores_n[ind]} \: {scores_f[ind]}"

    display(clips[ind][0],clips[ind][1],info,score)

def displayCutout(ind):
    if ind >len(cutouts):
        print("cutout ind out of range")
        return
    info=f"cutout ind {ind} time {cutouts[ind][0]} - {cutouts[ind][1]} len {cutouts[ind][1]-cutouts[ind][0]}"
    print(info)
    display(cutouts[ind][0],cutouts[ind][1],info)

def display(start,end,title,score=""):
    """直接调用FFmpeg命令行剪辑视频"""
    # FFmpeg命令：-i 输入文件 -ss 开始时间 -to 结束时间 -c:v 视频编码 -c:a 音频编码 输出文件
    if score!="":
        drawOpt=r"drawtext=text='%{pts\:hms}':x=10:y=h-30:fontsize=24:fontcolor=white,drawtext=text='%{pts}':x=10:y=h-60:fontsize=24:fontcolor=white,drawtext=fontfile=/fonts/simhei.ttf:text='"+score+r"':x=20:y=20:fontsize=60:fontcolor=white:shadowy=2:alpha=0.8"
    else:
        drawOpt=r"drawtext=text='%{pts\:hms}':x=10:y=h-30:fontsize=24:fontcolor=white,drawtext=text='%{pts}':x=10:y=h-60:fontsize=24:fontcolor=white"
    cmd = [
        "ffplay",
        "-ss", str(start),         # 开始时间（秒）
        "-t", str(end-start),           # 结束时间（秒）
        "-window_title", title,
        # "-autoexit",
        # "-stats",
        "-seek_interval", "1",
        "-vf", drawOpt,
        "-top","50","-left","0",
        video_path
    ]
    if picture_scale!=1:
        widthVideo, heightVideo = clip.size
        cmd[-1:-1]=["-x",str(int(widthVideo*picture_scale)),
                    "-y",str(int(heightVideo*picture_scale))]
    # print(cmd)
    global ffplay_title
    ffplay_title=title
    # 执行命令
    f=open('ffplay.log', 'w', encoding='utf-8')
    result = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT)

def next_clip():
    if last_clip_ind+1<len(clips):
        displayClip(last_clip_ind+1)
    else:
        print(f"ind {last_clip_ind} is the last clip")

def next_long_cutout(ind):
    c=sorted(enumerate(cutouts),key=lambda x:-(x[1][1]-x[1][0]))
    for i in range(len(c)):
        if c[i][0]==ind:
            i=i+1
            break
    if i>len(c):
        print("no more cutouts")
        return
    displayCutout((c[i][0]))

def save():
    dumpdata(fr"{output_dir}\{cfg["clips_result_storage"]}",clips)
    global last_save_time
    last_save_time=time.time()
    genCutouts()
    with open("ffplay_scale_size.txt","w") as f:
        f.write(str(picture_scale))
    saveScores()

    with open("last_processed_video.txt", "w") as file:
        file.write(video_path)

    print("save clips success")

def getTimeFromCmd(s):
    try:
        f=float(s)
        return f
    except ValueError:
        t=parseTi(s)
        return t

def genCutouts():
    cutouts.clear()
    if len(clips)==0:
        cutouts.append([0,clip.duration])
        return
    if clips[0][0]!=0:
        cutouts.append([0,clips[0][0]])
    for i in range(len(clips)-1):
        cutouts.append([clips[i][1],clips[i+1][0]])
    if clips[-1][1]<clip.duration:
        cutouts.append([clips[-1][1], clip.duration])

def formatSecForFileName(t):
    min=int(t/60)
    sec=t-min*60
    return fr"{min}_{sec:.3f}"

def formatSec(t):
    min=int(t/60)
    sec=t-min*60
    return fr"{min}:{sec:.3f}"

def genClip(ind):
    start,end =clips[ind]
    t1=formatSecForFileName(start)
    t2=formatSecForFileName(end)
    cmd = [
        "ffmpeg",
        "-y",
        "-ss", str(start),         # 开始时间（秒）
        "-to", str(end),           # 结束时间（秒）
        # "-vf", r"drawtext=text='%{pts\:hms}':x=10:y=h-30:fontsize=24:fontcolor=white,drawtext=text='%{pts}':x=10:y=h-60:fontsize=24:fontcolor=white",
        "-i", video_path,
        "-c","copy",
        fr"{output_dir}\clips\clip_{ind}_{t1}_{t2}.mp4"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(f"done with clip {ind}")

def genMerged():
    f=open(fr"{output_dir}\clips\list.txt","w")
    for i,c in enumerate(clips):
        start,end =c
        t1=formatSecForFileName(start)
        t2=formatSecForFileName(end)
        fname=fr"clip_{i}_{t1}_{t2}.mp4"
        f.write(f"file '{fname}'\n")
        if not os.path.exists(fr"{output_dir}\clips\{fname}"):
            genClip(i)
    f.close()
    project_name=os.path.basename(video_path).removesuffix(".mp4")
    cmd = [
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-i", fr"{output_dir}\clips\list.txt",
        "-c", "copy",
        fr"{output_dir}\clips\{project_name}_edited .mp4"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(f"done with merged")

def genClipWithScore(ind,score=""):
    start,end =clips[ind]
    t1=formatSecForFileName(start)
    t2=formatSecForFileName(end)
    cmd = [
        "ffmpeg",
        "-ss", str(start),         # 开始时间（秒）
        "-to", str(end),           # 结束时间（秒）
        "-i", video_path,
        "-vf", rf"drawtext=text='{score}':x=10:y=10:fontsize=60:fontcolor=white"
        "-b:v","38000k",
        "-bufsize","10260k",
        "-c:a","copy",
        fr"{output_dir}\clips\score_{ind}_{t1}_{t2}.mp4"
    ]
    # print(' '.join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(f"done with clip {ind}")

def close_ffplay_processes():
    """关闭所有正在运行的ffplay进程"""
    try:
        # 执行taskkill命令强制关闭所有ffplay进程
        result = subprocess.run(
            ["taskkill", "/F", "/IM", "ffplay.exe"],
            capture_output=True,
            text=True
        )
        global ffplay_title
        ffplay_title=None
    except Exception as e:
        print(f"执行关闭命令失败: {str(e)}")

def echoHelp():
    help= \
'''当前支持的命令如下
play [index] 播放指定序号的片段，序号0开始。如果不加序号，默认播放当前片段。play命令可缩写为p
play cutout [index] 播放指定序号的被剪掉的片段，序号0开始。cutout命令可缩写为c
play all clips from [index] 播放所有片段，从指定序号开始。如果不加序号，默认从0开始。
next 下一片段
prev 上一片段
play 播放当前片段
clip [index] start/end +=  0.1 调整指定片段的起止时间。clip命令可以缩小为c。时间格式支持秒或者分秒(1:02.3)。
clip [index] start/end -=  0.1
clip [index] start/end =  10.88
clip [index] split 10.2 将指定片段从指定时间点分割为两段
clip add [start] [end] 添加一个片段，[start]和[end]为时间点。
clip del [index] 删除指定序号的片段。
save 保存片段分割。每5分钟自动保存一次。
clips 显示所有片段
clips sort length 显示所有片段，依照长度排序。
cutouts 显示所有被剪掉的片段
cutouts sort length 显示所有被剪掉的片段，依照长度排序。
scale 1.8 查看或设置缩放比例
'''
    print(help)

import win32gui
import win32process
import psutil

ffplay_title=""

def find_ffplay_window():
    # 查找ffplay进程
    for proc in psutil.process_iter(['pid', 'name']):
        if proc.info['name'] == 'ffplay.exe':
            # 获取进程所有窗口
            def callback(hwnd, pid):
                r=win32process.GetWindowThreadProcessId(hwnd)
                if r[1] == pid:
                    if win32gui.IsWindowVisible(hwnd):
                        return hwnd
                return None

            hwnd = win32gui.EnumWindows(callback, proc.info['pid'])
            return hwnd
    return None

def find_window_by_title(title):
    def callback(hwnd, extra):
        if win32gui.GetWindowText(hwnd) == title:
            extra.append(hwnd)
    hwnd_list = []
    win32gui.EnumWindows(callback, hwnd_list)
    return hwnd_list[0] if hwnd_list else None

def is_ffplay_focused():
    ffplay_hwnd = find_window_by_title(ffplay_title)
    foreground_hwnd = win32gui.GetForegroundWindow()
    return foreground_hwnd == ffplay_hwnd

cut_time=[]

# score_edit_current=True
shift_pressed = False

def keyboadrListener():
    from pynput import keyboard
    from pynput.keyboard import Key, KeyCode, Listener
    import threading

    def read_ffplay_current_time():
        #读取ffplay.log文件最后一行
        with open('ffplay.log', 'r', encoding='utf-8') as f:
            lines = f.readlines()
            times =[l.strip().split()[0] for l in lines]
            while len(times)>0:
                try:
                    current_time=float(times.pop())
                    break
                except:
                    pass
            return current_time

    def on_c_press():
        win_title=ffplay_title.split()
        current_time=read_ffplay_current_time()
        print(f"当前视频时间 {current_time}")
        global cut_time, clips
        if "clip" in win_title:
            clip_index=bisect.bisect_left(clips, current_time, key=lambda x: x[0])-1
            clip_index=max(0,clip_index)
            clip_index=min(len(clips)-1,clip_index)
            new_clip=clips[clip_index].copy()
            if current_time<new_clip[0] or current_time> new_clip[1]:
                return
            if abs(current_time-new_clip[0])<abs(current_time-new_clip[1]):
                new_clip[0]=current_time
            else:
                new_clip[1]=current_time
            print(f"clip {clip_index} trimmed , org {clips[clip_index]}, new {new_clip}")
            clips[clip_index]=new_clip
        elif "cutout" in win_title:
            cut_time.append(current_time)
            if len(cut_time)==2:
                new_clip=cut_time
                clip_index=bisect.bisect_left(clips, new_clip[0], key=lambda x: x[0])
                print(f"new clip insert in index {clip_index}")
                clips.insert(clip_index, new_clip)
                clips=merge(clips)
                genCutouts()
                cut_time=[]

    def on_press(key):
        # global score_edit_current
        global shift_pressed

        if not is_ffplay_focused():
            return
        try:
            if key in [Key.shift, Key.shift_l, Key.shift_r]:
                shift_pressed = True
                return
            if key.char.lower() in ['v','b','r']:
                if not "clip" in ffplay_title.split():
                    return
                curr=read_ffplay_current_time()
                t=clips[last_clip_ind].copy()
                if key.char.lower()=='v':
                    t[0]=curr
                    clips[last_clip_ind]=t
                    print(f"clip {last_clip_ind} start time set to {curr}")
                elif key.char.lower()=='b':
                    t[1]=curr
                    clips[last_clip_ind]=t
                    print(f"clip {last_clip_ind} end time set to {curr}")
                elif key.char.lower()=='r':
                    e=clips[last_clip_ind][1]
                    clips[last_clip_ind][1]=curr
                    clips.insert(last_clip_ind+1, [curr,e])
                    print(f"clip {last_clip_ind} split at {curr}")
                genCutouts()
            if key.char.lower() == 'c':
                on_c_press()
            if key.char.lower()==']':
                if "clip" in ffplay_title.split():
                    close_ffplay_processes()
                    next_clip()
                elif "cutout" in ffplay_title.split():
                    index=int(ffplay_title.split()[2])
                    close_ffplay_processes()
                    next_long_cutout(index)
            if key.char.lower()=='[':
                if "clip" in ffplay_title.split():
                    close_ffplay_processes()
                    displayClip(last_clip_ind-1)
            if key.char.lower()=='z':
                cut_time.clear()
                print("cut time clear")
            if key.char.lower()=='u':
                close_ffplay_processes()
                displayClip(last_clip_ind)
            if key.char.lower() in ['t','y','g','h']:
                # 没按shift默认处理上一个clip
                clip_index=last_clip_ind-1
                # 按下shift处理当前clip
                if shift_pressed:
                    clip_index+=1
                if clip_index<0 or clip_index>=len(clips):
                    return
                print(f"clip {clip_index}")
                if key.char.lower()=='t':
                    scores_raw[clip_index][0]+=1
                    print("near score +1")
                if key.char.lower()=='g':
                    print("near score -1")
                    scores_raw[clip_index][0]-=1
                if key.char.lower()=='y':
                    print("far score +1")
                    scores_raw[clip_index][1]+=1
                if key.char.lower()=='h':
                    print("far score -1")
                    scores_raw[clip_index][1]-=1
                genScores()
                # if not shift_pressed:
                #     close_ffplay_processes()
                #     displayClip(last_clip_ind)
            if key.char.lower()=='j':
                clip_index=last_clip_ind
                scores_raw[clip_index]=[0,0]
                print(f"clip {clip_index} scores reset")
                genScores()
            # if key.char.lower()=='e':
            #     score_edit_current=not score_edit_current
            #     print(f"score edit {"current" if score_edit_current else "prev"}")
        except AttributeError:
            pass

    def on_release(key):
        global shift_pressed
        if key in [Key.shift, Key.shift_l, Key.shift_r]:
            shift_pressed = False
    # 启动监听线程
    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.daemon = True
    listener.start()

def commandMode():
    keyboadrListener()

    global video_path, clip,clips
    readLastProcessedVideo()
    try:
        echoHelp()
        if video_path=="":
            video_path=input("请输入要处理的视频路径：")

        initPath()

        while True:
            cmd=input("# ")
            # print(cmd)
            cmd=cmd.strip().split()
            if time.time()-last_save_time>5*60:
                print("haven't save for 5 min, auto saving")
                save()
            if len(cmd)==0:
                continue
            if cmd ==["open","clip","folder"]:
                os.startfile(fr"{output_dir}\clips")
                continue
            match cmd[0]:
                case "vp":
                    print(f"视频路径 {video_path}")
                case "reinit":
                    initPath()
                case "scale":
                    global picture_scale
                    if len(cmd)==1:
                        print(f"缩放比例 scale {picture_scale}")
                        continue
                    picture_scale=float(cmd[1])
                case "play"|"p":
                    close_ffplay_processes()
                    if len(cmd)==1:
                        displayClip(last_clip_ind if last_clip_ind!=-1 else 0)
                    else:
                        if cmd[1]=="all" and cmd[2]=="clips":
                            from_ind=0
                            if len(cmd)>3 and cmd[3]=="from":
                                from_ind=int(cmd[4])
                            displayContinuous(from_ind)
                            continue
                        if cmd[1:]==["max", "cutout"]:
                            # 找到最长的cutout
                            c=max(cutouts,key=lambda x:x[1]-x[0])
                            info=f"max cutout time {c[0]} - {c[1]}"
                            print(info)
                            display(c[0],c[1],info)
                            continue
                        if cmd[1] in ["cutout", "c"]:
                            if len(cutouts)==0:
                                genCutouts()
                            if cmd[2] in ["length","l"]:
                                rank=int(cmd[3])
                                c=sorted(enumerate(cutouts),key=lambda x:-(x[1][1]-x[1][0]))
                                info=f"length rank {rank} cutout ind {c[rank][0]} time {c[rank][1][0]} - {c[rank][1][1]} len {c[rank][1][1]-c[rank][1][0]}"
                                print(info)
                                displayCutout(c[rank][0])
                                continue
                            displayCutout(int(cmd[2]))
                            continue

                        if cmd[1] in ["length","l"]:
                            rank=int(cmd[2])
                            c=sorted(enumerate(clips),key=lambda x:-(x[1][1]-x[1][0]))
                            info=f"length rank {rank} clip ind {c[rank][0]} time {c[rank][1][0]} - {c[rank][1][1]} len {c[rank][1][1]-c[rank][1][0]}"
                            print(info)
                            display(c[rank][1][0],c[rank][1][1],info)
                            continue
                        displayClip(int(cmd[1]))
                case "next"|"n":
                    close_ffplay_processes()
                    next_clip()
                case "prev":
                    close_ffplay_processes()
                    displayClip(last_clip_ind-1)
                case "save"|"s":
                    save()
                case "clips":
                    if len(cmd)==1:
                        for i,c in enumerate(clips):
                            print(i,c,c[1]-c[0])
                        continue
                    # sort length
                    sorted_pairs = sorted(enumerate(clips), key=lambda p: p[1][1]-p[1][0])
                    for i, val in sorted_pairs:
                        print(i, val)
                case "clip"|"c":
                    if cmd[1]=="add":
                        # clip_index=int(cmd[2])
                        # 根据new_clip[0]的值，通过二分查找，寻找片段在clips数组中应该插入的位置
                        new_clip=[getTimeFromCmd(cmd[2]),getTimeFromCmd(cmd[3])]
                        clip_index=bisect.bisect_left(clips, new_clip[0], key=lambda x: x[0])
                        print(f"new clip insert in index {clip_index}")
                        clips.insert(clip_index, new_clip)
                        clips=merge(clips)
                        genCutouts()
                        continue
                    elif cmd[1]=="del":
                        clip_index=int(cmd[2])
                        clips.pop(clip_index)
                        genCutouts()
                        continue
                    # clip modify
                    clip_index=int(cmd[1])
                    if len(cmd)==2:
                        print(f"clip ind {clip_index} time {clips[clip_index][0]} - {clips[clip_index][1]} ")
                        continue

                    if cmd[2] in ["start","end","s","e"]:
                        arr_index=0 if cmd[2] in ["start","s"] else 1
                        if cmd[3]=="+=":
                            clips[clip_index][arr_index]+= getTimeFromCmd(cmd[4])
                        elif cmd[3]=="-=":
                            clips[clip_index][arr_index]-= getTimeFromCmd(cmd[4])
                        elif cmd[3]=="=":
                            clips[clip_index][arr_index] = getTimeFromCmd(cmd[4])
                        clips=merge(clips)
                        genCutouts()
                        print(f"clip ind {clip_index} time {clips[clip_index][0]} - {clips[clip_index][1]} ")
                    elif cmd[2]=="split":
                        st=getTimeFromCmd(cmd[3])
                        e=clips[clip_index][1]
                        clips[clip_index][1]=st
                        clips.insert(clip_index+1, [st,e])
                        genCutouts()
                        print(f"clip ind {clip_index} time {clips[clip_index][0]} - {clips[clip_index][1]} ")
                        print(f"clip ind {clip_index+1} time {clips[clip_index+1][0]} - {clips[clip_index+1][1]} ")
                case "player":
                    player_index=int(cmd[1])
                    # if cmd[2]=="score":
                    #     print(player_index, clips[player_index][2])
                    # else:
                    #     display(player_index)
                case "quit":
                    save()
                    print("bye bye")
                    exit()
                case "cutouts":
                    if len(cutouts)==0:
                        genCutouts()
                    if len(cmd)==1:
                        for i,c in enumerate(cutouts):
                            print(i,c,c[1]-c[0])
                        continue
                    # sort by length
                    sorted_pairs = sorted(enumerate(cutouts), key=lambda p: p[1][1]-p[1][0])
                    for i, val in sorted_pairs:
                        print(i, val,val[1]-val[0])
                case "gen"|"g":
                    if not os.path.exists(fr"{output_dir}\clips"):
                        os.mkdir(fr"{output_dir}\clips")
                    if "overwrite" in cmd:
                        shutil.rmtree(fr"{output_dir}\clips")
                        os.mkdir(fr"{output_dir}\clips")
                    if cmd[1]=="all":
                        for i in range(len(clips)):
                            genClip(i)
                        continue
                    elif cmd[1]=="merged":
                        genMerged()
                        continue
                    clip_index=int(cmd[1])
                    genClip(clip_index)
                case "help"|"h":
                    echoHelp()
                case "open":
                    video_path=cmd[1]
                    # 如果tname不是以.mp4为后缀，加上
                    tname=os.path.basename(video_path)
                    if not tname.endswith(".mp4"):
                        tname+=".mp4"
                    fs=os.listdir(fr"output")
                    found=False
                    for file in fs:
                        if file==tname:
                            video_path="F:\\raw_badminton_video\\"+tname
                            print(f"open video {video_path}")
                            initPath()
                            found=True
                            break
                    if not found:
                        print(f"open video {video_path}")
                        initPath()
                case "cut":
                    ts=getTimeFromCmd(cmd[1])
                    te=getTimeFromCmd(cmd[2])
                    clips=subtract_intervals(clips,[[ts,te]])
                    genCutouts()
                case "do":
                    try:
                        f=open("do.py","r")
                        exec(f.read())
                        f.close()
                    except Exception as e:
                        print(f"do.py执行失败，错误信息：{str(e)}")
    except Exception as e:
        print(f"程序已崩溃:(，请检查输入是否正确，错误信息：{str(e)}")
        # save()
        input("请记录下错误信息，按回车退出")

class VideoCutterUI:
    def updateClipTable(self, disp=None):
        self.clip_table.delete(*self.clip_table.get_children())
        if disp is None:
            disp=enumerate(clips)
        for p in disp:
            i=p[0]
            c=p[1]
            self.clip_table.insert("", "end", values=(i, formatSec(c[0]), formatSec(c[1]), c[1] - c[0]))

    def __init__(self, root):
        self.root = root
        self.root.title("视频剪辑工具")
        self.root.geometry("930x550")
        self.root.resizable(True, True)

        # 变量初始化
        self.input_path = tk.StringVar(value=video_path)
        self.output_path = tk.StringVar()
        self.start_time = tk.StringVar(value="0.0")
        self.end_time = tk.StringVar(value="10.0")
        self.split_time=tk.StringVar(value="5.1")
        self.selected_clip_index=-1
        self.sort_states = {'len': True, 'index':True}  # True从小到大排序，False从大到小排序。
        self.last_click_column='index'
        self.display_clips=True # True展示片段，False展示cutouts

        self.create_widgets()

    def on_table_select(self, event):
        selected_item = self.clip_table.selection()[0]
        item_data = self.clip_table.item(selected_item, 'values')
        self.selected_clip_index=int(item_data[0])
        arr=clips if self.display_clips else cutouts
        self.start_time.set(str(arr[self.selected_clip_index][0]))
        self.end_time.set(str(arr[self.selected_clip_index][1]))

    def on_heading_click(self, column):
        if self.last_click_column!=column:
            self.sort_states = {'len': True, 'index':False}
        # 切换排序状态
        self.sort_states[column] = not self.sort_states[column]
        self.updateTableByColState(column, self.display_clips)

    def updateTableByColState(self, column, show_clips=True):
        c=clips if show_clips else cutouts
        if column == 'len':
            c=sorted(enumerate(c),key=lambda x:x[1][1]-x[1][0],reverse=not self.sort_states[column])
        elif column=='index':
            c=sorted(enumerate(c),key=lambda x:x[0],reverse=not self.sort_states[column])
        self.updateClipTable(c)
        self.last_click_column=column

    def create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 输入文件选择
        ttk.Label(main_frame, text="输入视频:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.input_path, width=50).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(main_frame, text="浏览...", command=self.browse_input).grid(row=0, column=2, padx=5, pady=5)

        # 时间设置
        # time_frame = ttk.Frame(main_frame)
        # time_frame.grid(row=1, column=0, columnspan=3, sticky=tk.W, pady=5)
        #
        # ttk.Label(time_frame, text="开始时间(秒):").grid(row=0, column=0, sticky=tk.W, padx=5)
        # ttk.Entry(time_frame, textvariable=self.start_time, width=10).grid(row=0, column=1, padx=5)
        #
        # ttk.Label(time_frame, text="结束时间(秒):").grid(row=0, column=2, sticky=tk.W, padx=5)
        # ttk.Entry(time_frame, textvariable=self.end_time, width=10).grid(row=0, column=3, padx=5)

        # 输出文件设置
        # ttk.Label(main_frame, text="输出视频:").grid(row=2, column=0, sticky=tk.W, pady=5)
        # ttk.Entry(main_frame, textvariable=self.output_path, width=50).grid(row=2, column=1, padx=5, pady=5)
        # ttk.Button(main_frame, text="浏览...", command=self.browse_output).grid(row=2, column=2, padx=5, pady=5)

        # 剪辑按钮
        control_frame=ttk.Frame(main_frame)
        control_frame.grid(row=1, column=0, columnspan=3, sticky=tk.W, pady=5)
        ttk.Button(control_frame, text="播放", command=self.play_clip).grid(row=0, column=0, sticky=tk.W, padx=5)
        ttk.Button(control_frame, text="新增", command=self.add_clip).grid(row=0, column=1, sticky=tk.W, padx=5)
        ttk.Button(control_frame, text="删除", command=self.delete_selected_clip).grid(row=0, column=2, sticky=tk.W, padx=5)
        ttk.Button(control_frame, text="保存", command=self.save_clips).grid(row=0, column=3, sticky=tk.W, padx=5)
        ttk.Button(control_frame, text="上一个", command=self.prev_clip).grid(row=0, column=4, sticky=tk.W, padx=5)
        ttk.Button(control_frame, text="下一个", command=self.next_clip).grid(row=0, column=5, sticky=tk.W, padx=5)
        ttk.Button(control_frame, text="生成选中片段", command=self.genClip).grid(row=0, column=6, sticky=tk.W, padx=5)
        ttk.Button(control_frame, text="生成所有片段", command=self.genAllClips).grid(row=0, column=7, sticky=tk.W, padx=5)
        ttk.Button(control_frame, text="生成合成视频", command=self.genMerged).grid(row=0, column=8, sticky=tk.W, padx=5)

        ttk.Entry(control_frame, textvariable=self.start_time, width=10).grid(row=1, column=0, padx=5)
        ttk.Entry(control_frame, textvariable=self.end_time, width=10).grid(row=1, column=1, padx=5)
        ttk.Button(control_frame, text="修改", command=self.modify_clip).grid(row=1, column=2, sticky=tk.W, padx=5)
        ttk.Entry(control_frame, textvariable=self.split_time, width=10).grid(row=1, column=3, padx=5)
        ttk.Button(control_frame, text="分割", command=self.split_clip).grid(row=1, column=4, sticky=tk.W, padx=5)
        self.clip_but= ttk.Button(control_frame, text="显示片段", command=self.switch_clips, state="disabled")
        self.clip_but.grid(row=1, column=5, sticky=tk.W, padx=5)
        self.cutout_but=ttk.Button(control_frame, text="显示废片", command=self.switch_clips)
        self.cutout_but.grid(row=1, column=6, sticky=tk.W, padx=5)
        ttk.Button(control_frame, text="解决音画不同步", command=lambda: self.genMerged(True)).grid(row=1, column=7, sticky=tk.W, padx=5)

        # 创建表格结构
        tree_frame=ttk.Frame(main_frame)
        tree_frame.grid(row=2, column=0, columnspan=4, rowspan=4, sticky=tk.W, pady=5)

        self.clip_table = ttk.Treeview(tree_frame, columns=("index", "start", "end", "len"), show="headings",height=80)#.grid(row=2,padx=5)
        # clip_table.pack(fill="x", expand=True)
        self.clip_table.heading("index", text="序号",command=lambda: self.on_heading_click("index"))
        self.clip_table.heading("start", text="开始时间")
        self.clip_table.heading("end", text="结束时间")
        self.clip_table.heading("len", text="长度",command=lambda: self.on_heading_click("len"))
        self.clip_table.bind("<<TreeviewSelect>>", self.on_table_select)

        # 添加滚动条
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.clip_table.yview)
        # scrollbar.grid(row=0, column=1, sticky=tk.NS)
        self.clip_table.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.clip_table.pack(fill="both", expand=True)

        # # 状态显示区域
        ttk.Label(main_frame, text="处理状态:").grid(row=6, column=0, sticky=tk.NW, pady=5)
        self.status_text = Text(main_frame, height=6, width=70, wrap=tk.WORD)
        self.status_text.config(state=tk.DISABLED)
        self.status_text.grid(row=6, column=1, columnspan=1, padx=5, pady=5,sticky=tk.EW)
        scrollbar = ttk.Scrollbar(main_frame, command=self.status_text.yview)
        scrollbar.grid(row=6, column=3, sticky=tk.NS)
        self.status_text.config(yscrollcommand=scrollbar.set)

        # 设置网格权重，使控件自适应窗口大小
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)

        self.log("程序加载完成，请选择要处理的视频")

    def loadVideoClipsUpdateUI(self):
        self.input_path.set(video_path)
        self.updateClipTable()
        self.log(f"已选择视频: {video_path}")

    def switch_clips(self):
        self.display_clips=not self.display_clips
        self.clip_but.config(state="normal" if not self.display_clips else "disabled")
        self.cutout_but.config(state="normal" if self.display_clips else "disabled")
        if self.display_clips:
            disp_col='index'
            self.sort_states['index']=True
        else:
            disp_col='len'
            self.sort_states['len']=False
        self.updateTableByColState(disp_col,self.display_clips)

    def browse_input(self):
        """浏览选择输入视频文件"""
        file_path = filedialog.askopenfilename(
            filetypes=[("视频文件", "*.mp4;*.avi;*.mov;*.mkv;*.flv")],
            title="选择输入视频"
        )
        if file_path:
            self.input_path.set(file_path)
            # 自动生成输出路径
            input_dir, input_name = os.path.split(file_path)
            global video_path
            video_path=file_path
            initPath()
            self.updateClipTable()
            self.log(f"已选择视频: {video_path}")
            # name, ext = os.path.splitext(input_name)
            # default_output = os.path.join(input_dir, f"{name}_cut{ext}")
            # self.output_path.set(default_output)

    def browse_output(self):
        """浏览选择输出视频路径"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".mp4",
            filetypes=[("MP4文件", "*.mp4"), ("所有文件", "*.*")],
            title="保存输出视频"
        )
        if file_path:
            self.output_path.set(file_path)

    def log(self, message):
        """在状态区域显示消息"""
        self.status_text.config(state=tk.NORMAL)
        self.status_text.insert(END, message + "\n")
        self.status_text.see(END)  # 滚动到底部
        self.status_text.config(state=tk.DISABLED)
        self.status_text.update_idletasks()

    def select_table_item(self,index):
        if not index in range(0,len(self.clip_table.get_children())):
            return
        next_item = self.clip_table.get_children()[index]
        self.clip_table.selection_set(next_item)
        self.clip_table.focus(next_item)

    def play_clip(self):
        close_ffplay_processes()
        if self.display_clips:
            displayClip(self.selected_clip_index)
        else:
            displayCutout(self.selected_clip_index)
        self.log(f"正在播放视频 index {self.selected_clip_index}")

    def delete_selected_clip(self):
        if not self.display_clips:
            self.log("只支持删除视频片段")
            return
        selected = self.clip_table.selection()
        if selected:
            index = int(self.clip_table.item(selected[0], 'values')[0])
            clips.pop(index)
            genCutouts()
            self.updateClipTable()

    def prev_clip(self):
        if not self.display_clips:
            self.log("只支持播放视频片段")
            return
        play_index=self.selected_clip_index-1
        if play_index in range(0,len(clips)):
            close_ffplay_processes()
            displayClip(play_index)
            self.selected_clip_index=play_index
            self.select_table_item(play_index)

    def next_clip(self):
        if not self.display_clips:
            self.log("只支持播放视频片段")
            return
        play_index=self.selected_clip_index+1
        if play_index in range(0,len(clips)):
            close_ffplay_processes()
            displayClip(play_index)
            self.select_table_item(play_index)
            self.selected_clip_index=play_index

    def save_clips(self):
        save()
        self.log("已成功保存修改")

    def genClip(self):
        if not os.path.exists(fr"{output_dir}\clips"):
            os.mkdir(fr"{output_dir}\clips")
        selected = self.clip_table.selection()
        if not selected:
            return
        clip_index = int(self.clip_table.item(selected[0], 'values')[0])
        genClip(clip_index)
        self.log(f"已生成片段 index {clip_index}")

    def genAllClips(self):
        if not os.path.exists(fr"{output_dir}\clips"):
            os.mkdir(fr"{output_dir}\clips")
        for i in range(len(clips)):
            genClip(i)
            print(f"已生成片段 {i}")
            self.log(f"已生成片段 {i}")
        self.log("已生成所有片段")

    def genMerged(self,sync=False):
        if not os.path.exists(fr"{output_dir}\clips"):
            os.mkdir(fr"{output_dir}\clips")

        f=open(fr"{output_dir}\clips\list.txt","w")
        for i,c in enumerate(clips):
            start,end =c
            t1=formatSecForFileName(start)
            t2=formatSecForFileName(end)
            fname=fr"clip_{i}_{t1}_{t2}.mp4"
            f.write(f"file '{fname}'\n")
        f.close()

        self.genAllClips()

        project_name=os.path.basename(video_path).removesuffix(".mp4")
        cmd = [
            "ffmpeg",
            "-y",
            "-f", "concat",
            "-i", fr"{output_dir}\clips\list.txt",
            "-c", "copy",
            fr"{output_dir}\clips\{project_name}_edited .mp4"
        ]
        if sync:
            cmd[-1:-1]=["-safe","0",
                        "-fflags","+genpts",
                        "-vsync","0"]
        result = subprocess.run(cmd, capture_output=True, text=True)

        self.log("已生成合成视频")

    def add_clip(self):
        global clips
        new_clip=[getTimeFromCmd(self.start_time.get()),getTimeFromCmd(self.end_time.get())]
        clip_index=bisect.bisect_left(clips, new_clip[0], key=lambda x: x[0])
        self.log(f"新片段插入位置 index {clip_index}")
        clips.insert(clip_index, new_clip)
        clips=merge(clips)
        genCutouts()
        self.updateTableByColState(self.last_click_column,self.display_clips)

    def modify_clip(self):
        global clips
        selected = self.clip_table.selection()
        if not selected:return
        clip_index = int(self.clip_table.item(selected[0], 'values')[0])
        if self.display_clips:
            clips[clip_index]=[getTimeFromCmd(self.start_time.get()),getTimeFromCmd(self.end_time.get())]
        else:
            org_interval=cutouts[clip_index]
            new_interval=[getTimeFromCmd(self.start_time.get()),getTimeFromCmd(self.end_time.get())]
            add_interval=subtract_intervals([org_interval], [new_interval])
            for i in add_interval:
                clip_index=bisect.bisect_left(clips, i[0], key=lambda x: x[0])
                clips.insert(clip_index+1, i)
            clips=merge(clips)

        genCutouts()
        self.updateTableByColState(self.last_click_column,self.display_clips)

    def split_clip(self):
        if not self.display_clips:
            self.log("只支持视频片段")
            return
        selected = self.clip_table.selection()
        if not selected:
            return
        clip_index = int(self.clip_table.item(selected[0], 'values')[0])

        st=getTimeFromCmd(self.split_time.get())
        e=clips[clip_index][1]
        clips[clip_index][1]=st
        clips.insert(clip_index+1, [st,e])
        genCutouts()
        self.updateClipTable()
        self.log(f"clip ind {clip_index} time {clips[clip_index][0]} - {clips[clip_index][1]} ")
        self.log(f"clip ind {clip_index+1} time {clips[clip_index+1][0]} - {clips[clip_index+1][1]} ")

app=None

def guiMode():
    root = Tk()
    global app
    app = VideoCutterUI(root)
    readLastProcessedVideo()
    if video_path!="":
        app.loadVideoClipsUpdateUI()
    root.mainloop()

if __name__ == "__main__":
    if "-gui" in sys.argv:
        guiMode()
    else:
        commandMode()
