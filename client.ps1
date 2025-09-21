$video = $args[0]
#$video = "f:\raw_badminton_video\VID_20250917_192813_HSR_120.mp4"
$item = Split-Path $video -Leaf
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
        exit
    }
}

python.exe .\skeleton_extract.py $video
#python.exe .\analyze_pose.py $video
#python.exe .\cut_video.py $video
python.exe .\client.py $video