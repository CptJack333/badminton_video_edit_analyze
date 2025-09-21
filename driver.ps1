$myArray = @(

#    "VID_20250312_173938.mp4",
#    "VID_20250312_171310.mp4"
#    "王水250223.mp4",
#    "任西蒙250225.mp4",
#    "水高250223.mp4"
#    "f胡250223.mp4"
#    "任250225.mp4",
#    "王哪跑250223.mp4",
#    "VID_20250417_214917_HSR_120.mp4"
#    "VID_20250314_152328.mp4"

#    "任250225.mp4"
#    "VID_20250618_212830_HSR_120.mp4"
#    "VID_20250618_211633_HSR_120.mp4"

#    "SiF250223.mp4"
#    "f17d41331d94ca7697ba49a6c0653e36.mp4"

    "VID_20250921_154558_HSR_120.mp4"
#    "VID_20250921_142255_HSR_120.mp4"
#    "VID_20250921_144613_HSR_120.mp4"
#    "VID_20250921_153124_HSR_120.mp4"
)

$root_path="D:\code\SkateFormer\match_videos\"
$raw_video_path="H:\raw_badminton_video\"

function ballProcess{
    #球路检测处理前后拖沓
    rm "D:\code\WASB-SBDT\datasets\badminton\mytest1\video\*"
    echo $raw_video_path_wsl$item > "D:\code\WASB-SBDT\datasets\badminton\mytest1\video\src_video.txt"
    $clip_path=$root_path+"output\" + $item + "\clips.out"
    cp $clip_path  "D:\code\WASB-SBDT\datasets\badminton\mytest1\video\"

    # 在后台启动 wsl ./wasb.sh
    $process = Start-Process -FilePath "wsl" -ArgumentList "./wasb.sh" -PassThru -NoNewWindow
    # 循环检查进程是否结束，每次等待 1 秒
    while (-not $process.HasExited) {
        $latestFolder = Get-ChildItem -Path "D:\code\WASB-SBDT\outputs\main\" -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        $logPath = "D:\code\WASB-SBDT\outputs\main\" + $latestFolder.Name + "\main.log"
        $last30Lines = Get-Content -Path $logPath -Tail 30
        $last30Lines
        $process.WaitForExit(3000)
    }
    Write-Host "wsl ./wasb.sh 已完成"

    $ballJsonFolder = $root_path + "output\" + $item + "\ball_json"
    # 检查文件夹是否存在，若不存在则创建
    if (-not (Test-Path -Path $ballJsonFolder -PathType Container)) {
        New-Item -ItemType Directory -Path $ballJsonFolder | Out-Null
    }

    $latestFolder = Get-ChildItem -Path "D:\code\WASB-SBDT\outputs\main\" -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1

    $cpPath="D:\code\WASB-SBDT\outputs\main\"+$latestFolder.Name+"\*det.json"
    cp $cpPath $root_path"output\"$item"\ball_json\"
    python.exe .\ball_post_process.py $video
}

function packVideoCutter{
    rm -r dist\video_cutter
    pyinstaller.exe .\video_cutter.py
    cp config.yml dist\video_cutter
    cp D:\ffmpeg-master-latest-win64-gpl-shared\bin\* dist\video_cutter
}

function Convert-ToWslPath {
    param(
        [string]$WindowsPath
    )
    # 提取驱动器字母并转换为小写
    $drive = $WindowsPath.Substring(0, 1).ToLower()
    # 替换路径分隔符并组合WSL路径格式
    $wslPath = $WindowsPath.Substring(2).Replace('\', '/')
    return "/mnt/$drive$wslPath"
}

$raw_video_path_wsl = Convert-ToWslPath $raw_video_path

if ($args[0] -eq '-pack_video_cutter') {
    packVideoCutter
    exit
}

foreach ($item in $myArray)
{
    $video = $raw_video_path + $item
    echo "current video is " $video

    if ($args -contains '-only_ball_process') {
        ballProcess
        exit
    }

    $court_pos_path = $root_path+"output\" + $item + "\court_pos.txt"
    if (-Not (Test-Path $court_pos_path)) {
        python.exe .\court_frame.py $video &&
        wsl ./detect_court $item #--single_frame
        $court_output = $root_path+"output\" + $item + "\court_frames\court.jpg"
        Start-Process $court_output
        # 手动判断场地是否检测准确
        $userInput = Read-Host "请确认场地边线检测结果。是否继续？(y/n)"
        if($userInput -eq "n")
        {
            wsl ./detect_court $item --single_frame
            $court_output = $root_path+"output\" + $item + "\court_frames\court.jpg"
            Start-Process $court_output
            $userInput = Read-Host "请确认场地边线检测结果。是否继续？(y/n)"
        }

        if ($userInput -ne "y")
        {
            Write-Host "用户选择退出。"
            $a=$root_path+"output\" + $item + "\court_not_confirmed"
            New-Item $a
            #            exit
        }
    }
}

foreach ($item in $myArray)
{
    $video = $raw_video_path + $item
    echo "current video is " $video

    python.exe .\skeleton_extract.py $video
}

foreach ($item in $myArray)
{

    $a=$root_path+"output\" + $item + "\court_not_confirmed"
    if (Test-Path $a)
    {
        continue
    }

    $video = $raw_video_path + $item
    echo "current video is " $video

    python.exe .\analyze_pose.py $video &&
    python.exe .\cut_video.py $video

    if ($args -contains '-ball_process') {
        ballProcess
    }

    echo $video > last_processed_video.txt

    python.exe .\correctness_eval.py $video
#    python.exe .\gen_video.py $video
}