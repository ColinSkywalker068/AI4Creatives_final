#!/bin/bash
# usage: run.sh build <which>          -> builds work.blend
#        run.sh stills "<scene>" pct frames,list
#        run.sh sheet out.jpg files...
S="C:/Users/ADMINI~1/AppData/Local/Temp/claude/s/618586072386/scratchpad"
B="$S/blender/blender-4.4.3-windows-x64/blender.exe"
HERE="$(cd "$(dirname "$0")" && pwd)"
case "$1" in
  build)
    "$B" -b --disable-autoexec "$S/src/AI4Creatives_final-main/rooster-opening/Rooster-Opening-Edit.blend" --python "$HERE/build.py" -- "$2" "$S" 2>&1 | grep -E "Error|Traceback|BUILD|line [0-9]|BURST|HIT|PUNCH|KNOB|LASH|DOORWAY|SOLVE|PLANT|File \"" | head -30 ;;
  stills)
    "$B" -b --disable-autoexec "$S/work.blend" -S "$2" --python "$S/bscripts/stills.py" -- "$S/test" "$3" "$4" 2>&1 | grep -E "Error|Traceback" ;;
  sheet)
    out="$2"; shift 2; cd "$S/test" && python "$S/sheet.py" "$out" "$@" ;;
esac
