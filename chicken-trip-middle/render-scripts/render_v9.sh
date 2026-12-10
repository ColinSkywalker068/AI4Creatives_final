#!/bin/bash
S="C:/Users/ADMINI~1/AppData/Local/Temp/claude/s/618586072386/scratchpad"
B="$S/blender/blender-4.4.3-windows-x64/blender.exe"
r() { "$B" -b --disable-autoexec "$S/work.blend" -S "$1" -s "$2" -e "$3" -a > "$S/frames/log_${1:0:2}.txt" 2>&1; echo "done $1 $(grep -c Saved "$S/frames/log_${1:0:2}.txt")"; }
r "10 • Fall from the sky" 45 125
r "15 • The two roasts" 1 61
r "18 • Red giant" 1 39
r "19 • Through the roof" 1 27
r "23 • Neck lash" 1 53
