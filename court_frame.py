import multiprocessing
import os
import sys
from builtins import float

import cv2
import numpy as np
from moviepy.editor import VideoFileClip
from util import  *

if len(sys.argv)>=2:
    video_path=sys.argv[1]
else:
    # name="west.mp4"
    name="威250301.mp4"
    video_path=fr"D:\code\SkateFormer\match_videos\badminton_videos\{name}"
    # video_path=fr"D:\code\SkateFormer\match_videos\网友试用\{name}"
project_name=os.path.basename(video_path)
output_dir=fr"output/{project_name}"
cfg=readConfig()
name=project_name.removesuffix(".mp4")
ans_path=fr"D:\code\SkateFormer\match_videos\badminton_videos\{name}.txt"
output_path=fr"D:\code\SkateFormer\match_videos\output\{name}.mp4"
clip=VideoFileClip(video_path)
duration=clip.duration

if __name__ == '__main__':
    if not os.path.exists(fr"{output_dir}\court_frames"):
        os.makedirs(fr"{output_dir}\court_frames")

    for i in range(16):
        frame=clip.get_frame((1+i)/20*duration)
        frame=cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        if frame.shape[0] > 720 or frame.shape[1] > 1280:
            frame=cv2.resize(frame, None, fx=0.5, fy=0.5)
        cv_imwrite(fr"{output_dir}\court_frames\pic{i}.jpg",frame)
