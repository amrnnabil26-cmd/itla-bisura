#!/bin/bash
# full render: 4 processes, then the dark composite and the encodes. PY=python with bpy
cd "$(dirname "$0")"; PY=${PY:-python}; R=..
for i in 1 2 3 4; do $PY render.py $i 120 4 > /dev/null 2>&1 & done; wait
[ "$(ls $R/frames/alpha | wc -l)" = 120 ] || { echo "missing frames"; exit 1; }
mkdir -p $R/frames/dark; BG=0x343A54
A="-framerate 24 -i $R/frames/alpha/f_%04d.png"
ffmpeg -v error -y $A -f lavfi -i color=$BG:s=1080x1920:r=24 -filter_complex "[1][0]overlay=shortest=1:format=gbrp,format=rgb24" $R/frames/dark/f_%04d.png
ffmpeg -v error -y -framerate 24 -i $R/frames/dark/f_%04d.png -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -crf 14 -preset slow -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart $R/test_5s_dark.mp4
# H.264 has no alpha channel, so the transparent version is ProRes 4444 (editors) and VP9 (web)
ffmpeg -v error -y $A -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le -qscale:v 9 $R/test_5s_transparent.mov
ffmpeg -v error -y $A -c:v libvpx-vp9 -pix_fmt yuva420p -crf 20 -b:v 0 -row-mt 1 $R/test_5s_transparent.webm
