import os
import shutil
import sys
import random
import requests

from util import *

video_path=sys.argv[1]
project_name=os.path.basename(video_path)
output_dir=fr"output/{project_name}"

if os.path.exists(fr"{output_dir}/video_info.out"):
    os.remove(fr"{output_dir}/video_info.out")
info=readVideoInfo(video_path)
dumpdata(fr"{output_dir}/video_info.out",info)

if os.path.exists(fr"{output_dir}/court_frame_size.out"):
    os.remove(fr"{output_dir}/court_frame_size.out")
out_frame_size=cv_imread(fr"{output_dir}/court_frames/pic0.jpg").shape
dumpdata(fr"{output_dir}/court_frame_size.out",out_frame_size)

ID=datetime.now().strftime("%Y%m%d%H%M%S")+f"{random.getrandbits(32):08x}"
print(f"ID: {ID}")

os.makedirs(fr"{output_dir}\{ID}")
shutil.copy(fr"{output_dir}\{cfg["skeleton_storage"]}",fr"{output_dir}\{ID}\{cfg["skeleton_storage"]}")
shutil.copy(fr"{output_dir}\{cfg["2dskeleton_storage"]}",fr"{output_dir}\{ID}\{cfg["2dskeleton_storage"]}")
shutil.copy(fr"{output_dir}\video_info.out",fr"{output_dir}\{ID}\video_info.out")
shutil.copy(fr"{output_dir}\court_pos.txt",fr"{output_dir}\{ID}\court_pos.txt")
shutil.copy(fr"{output_dir}\court_frame_size.out",fr"{output_dir}\{ID}\court_frame_size.out")
shutil.make_archive(fr"{output_dir}\{ID}", 'zip', fr"{output_dir}\{ID}")

url=cfg["server_url"]
files = {'files': open(fr"{output_dir}\{ID}.zip", 'rb')}
# files = {'files': open("client.py", 'rb')}
print(f"posting requset to {url}")
response = requests.post(url, files=files)
print(f"response status code: {response.status_code}")
# 保存到本地（当前工作目录）
with open(fr"{output_dir}\clips.out", "wb") as f:
    f.write(response.content)

files["files"].close()
shutil.rmtree(fr"{output_dir}\{ID}")
os.remove(fr"{output_dir}\{ID}.zip")
