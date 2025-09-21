import glob
import shutil

import json
import os
import sys

if len(sys.argv)>=2:
    video_path=sys.argv[1]
else:
    name="VID_20250614_103509_HSR_120.mp4"
    video_path=fr"D:\code\SkateFormer\match_videos\badminton_videos\{name}"
    # video_path=fr"D:\code\SkateFormer\match_videos\网友试用\{name}"

project_name=os.path.basename(video_path)
output_dir=fr"output/{project_name}"

from util import *
info=readVideoInfo(video_path)
fps=info["fps"]

shutil.copy(fr"{output_dir}\clips.out", fr"{output_dir}\clips.out.before_ball")
clip_intervals=readData(fr"{output_dir}\clips.out")

slow_threshold=0.8

for i,c in enumerate(clip_intervals):
    clip_index=i
    oclip=[0, 0]
    oclip[0], oclip[1] = c
    json_name=fr"mytest1_clip_{i}_det.json"
    json_path=fr"{output_dir}\ball_json\{json_name}"
    if not os.path.exists(json_path):
        continue
    f=open(json_path)
    ball_data=json.load(f)

    ball_out_time=-1
    for k in ball_data:
        v=ball_data[k]
        if v["visi"]==True:
            ball_out_frame=int(os.path.basename(k).removesuffix(".png"))
            ball_out_time=ball_out_frame/fps
            break
    if ball_out_time>slow_threshold:
        clip_intervals[clip_index][0]+=ball_out_time-0.3

    ball_stop_time=-1
    clip_len=clip_intervals[clip_index][1]-clip_intervals[clip_index][0]
    for k in reversed(ball_data):
        v=ball_data[k]
        if v["visi"]==True:
            last_ball_frame=int(os.path.basename(k).removesuffix(".png"))
            ball_stop_time=last_ball_frame/fps
            break
    if clip_len-ball_stop_time>slow_threshold:
        clip_intervals[clip_index][1]-=clip_len-ball_stop_time-0.3

    if oclip[0]!=clip_intervals[clip_index][0] or oclip[1]!=clip_intervals[clip_index][1]:
        print(fr"{c}, index{clip_index}, old clip {oclip}, new clip {clip_intervals[clip_index]}")
    if oclip[0]!=clip_intervals[clip_index][0]:
        print(fr"head - {clip_intervals[clip_index][0]-oclip[0]}")
    if oclip[1]!=clip_intervals[clip_index][1]:
        print(fr"tail - {oclip[1]-clip_intervals[clip_index][1]}")

dumpdata(fr"{output_dir}\{cfg["clips_result_storage"]}",clip_intervals)
