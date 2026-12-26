#!/bin/sh
# Local only. The public animation consumes plates/phone-safe.png.
set -eu
cd "$(dirname "$0")/.."
src=cache/phone.jpg
out=cache/phone-safe.png
size=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=s=x:p=0 "$src")
[ "$size" = 1280x2781 ] || { echo "请按截图尺寸 $size 重新标定图标和名称位置。" >&2; exit 1; }

# Blur the whole desktop first, including badges, labels, status bar and dock.
# Keep the sharp branch bounded to the last-row app before feathering its edge.
ffmpeg -nostdin -v error -y -i "$src" -filter_complex '
[0:v]format=gbrp,split[bg][fg];
[bg]scale=160:348:flags=area,gblur=sigma=4:steps=3,scale=1280:2781:flags=bicubic[soft];
[fg]crop=280:340:638:1809,split[detail][mask];
[mask]format=gray,drawbox=c=black:t=fill,drawbox=x=22:y=24:w=234:h=233:c=white:t=fill,drawbox=x=43:y=236:w=191:h=80:c=white:t=fill,gblur=sigma=7:steps=3[m];
[detail][m]alphamerge[app];
[soft][app]overlay=x=638:y=1809:format=gbrp,format=rgb24[v]
' -map '[v]' -frames:v 1 -update 1 "$out"
echo "已保存到 ${out}。请放大核对清晰区域仅含海马卷卷图标和名称。"
