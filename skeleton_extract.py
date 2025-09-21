import multiprocessing
import os
import sys
import mediapipe as mp
from moviepy.video.io.VideoFileClip import VideoFileClip

from util import *

cfg=readConfig()
skeleton_extract_fps=cfg["skeleton_extract_fps"]

if len(sys.argv)>=2:
    video_path=sys.argv[1]
else:
    name="王哪跑250223.mp4"
    video_path=fr"D:\code\SkateFormer\match_videos\badminton_videos\{name}"
    # video_path=fr"D:\code\SkateFormer\match_videos\网友试用\{name}"


project_name=os.path.basename(video_path)
output_dir=fr"output/{project_name}"

if os.path.exists(fr"{output_dir}\{cfg["skeleton_storage"]}") and os.path.exists(fr"{output_dir}\{cfg["2dskeleton_storage"]}"):
    exit()

if not os.path.exists(output_dir):
    os.makedirs(output_dir)
    os.makedirs(fr"{output_dir}/clips")

mp_holistic = mp.solutions.holistic
holistic = mp_holistic.Holistic(static_image_mode=False, model_complexity=2, enable_segmentation=False, min_detection_confidence=0.5)

info=readVideoInfo(video_path)
fps=info["fps"]
frame_count=info["frame_count"]
duration=info["duration"]
skeleton_extract_fps=cfg["skeleton_extract_fps"]
def extract_skeleton(index):
    clip= VideoFileClip(video_path)

    begin_time=duration / num_worker*index
    current_video_sec = begin_time
    last_log_time=current_video_sec
    world_landmarks = []
    landmarks = []
    while current_video_sec<begin_time+duration/num_worker:
        if current_video_sec-last_log_time>=1.5:
            print(fr"worker{index} handling {(current_video_sec-begin_time)/(duration/num_worker)*100}%")
            last_log_time=current_video_sec
        frame = clip.get_frame(current_video_sec)
        # 调用谷歌media pipe进行人体骨架检测。
        results = holistic.process(frame)
        wlm=[]
        if results.pose_world_landmarks:
            for landmark in results.pose_world_landmarks.landmark:
                wlm.append([landmark.x, landmark.y, landmark.z, landmark.visibility])
        world_landmarks.append(wlm)
        lm=[]
        if results.pose_landmarks:
            for landmark in results.pose_landmarks.landmark:
                lm.append([landmark.x, landmark.y, landmark.z, landmark.visibility])
        landmarks.append(lm)
        current_video_sec += 1 / skeleton_extract_fps
    dumpdata(fr"{output_dir}\skeletons{index}.out",world_landmarks)
    dumpdata(fr"{output_dir}\2dskeletons{index}.out",landmarks)
    clip.close()


num_worker=cfg["skeleton_extract_num_worker"]
def extract_master():
    worker_process=[]
    for i in range(num_worker):
        worker_process.append(multiprocessing.Process(target=extract_skeleton, args=(i,)))
        worker_process[i].start()
    for w in worker_process:
        w.join()

    sk=[]
    tdsk=[]
    for i in range(num_worker):
        world_landmarks=readData(fr"{output_dir}\skeletons{i}.out")
        landmarks=readData(fr"{output_dir}\2dskeletons{i}.out")
        sk.extend(world_landmarks)
        tdsk.extend(landmarks)
        os.remove(fr"{output_dir}\skeletons{i}.out")
        os.remove(fr"{output_dir}\2dskeletons{i}.out")

    dumpdata(fr"{output_dir}\{cfg["skeleton_storage"]}",sk)
    dumpdata(fr"{output_dir}\{cfg["2dskeleton_storage"]}",tdsk)
    with open(fr"{output_dir}\skeleton_stat.txt",'w') as f:
        f.write(f"skeleton frames {len(sk)}\n")
        f.write(f"2d skeleton frames {len(tdsk)}\n")
        f.write(f"extract fps {skeleton_extract_fps}\n")
        f.write(f"video length {duration} fps {fps} frame_count {frame_count}\n")

if __name__ == '__main__':
    if not os.path.exists(fr"{output_dir}\{cfg["skeleton_storage"]}") or \
            not os.path.exists(fr"{output_dir}\{cfg[tdskeleton_storage]}"):
        extract_master()
