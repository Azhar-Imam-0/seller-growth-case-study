#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$ROOT/work"
OUT="$ROOT/output"
mkdir -p "$WORK" "$OUT"

command -v ffmpeg >/dev/null || { echo "ffmpeg is required"; exit 1; }
command -v ffprobe >/dev/null || { echo "ffprobe is required"; exit 1; }
command -v espeak-ng >/dev/null || { echo "espeak-ng is required"; exit 1; }

# Official Pexels download endpoints selected for The Lost Frequency.
declare -a IDS=(11999579 38868674 15019286 15365457 8319645)
declare -a DUR=(11 8 12 12 12)
declare -a NAMES=(radio studio fog corridor redlight)

for i in "${!IDS[@]}"; do
  id="${IDS[$i]}"
  file="$WORK/${NAMES[$i]}.mp4"
  if [[ ! -s "$file" ]]; then
    echo "Downloading Pexels video $id"
    curl --fail --location --retry 3 --retry-delay 2 \
      --user-agent "Mozilla/5.0 (compatible; MeloDriftRenderer/1.0)" \
      "https://www.pexels.com/download/video/$id/" -o "$file"
  fi
  if ! ffprobe -v error -select_streams v:0 -show_entries stream=codec_type -of csv=p=0 "$file" | grep -q video; then
    echo "Pexels download $id did not return a playable video. Stopping without publishing."
    exit 2
  fi
done

# A spoken Hindi warning; no paid TTS or external voice API.
espeak-ng -v hi -s 142 -p 38 -a 165 \
  "Raat ke do baje radio par apni hi awaaz sunai de, toh kabhi jawab mat dena." \
  -w "$WORK/narration.wav"

# Additional short radio lines, rendered from the story's original script.
espeak-ng -v hi -s 136 -p 28 -a 150 \
  "Rohan... peeche mat dekhna. Main kal se bol raha hoon. Bahut der ho gayi." \
  -w "$WORK/radio-voice.wav"

# Normalize each clip to vertical 1080x1920, apply a restrained dark horror grade,
# and cut to a deliberate 55-second montage.
for i in "${!IDS[@]}"; do
  src="$WORK/${NAMES[$i]}.mp4"
  dst="$WORK/scene_$((i+1)).mp4"
  duration="${DUR[$i]}"
  ffmpeg -hide_banner -loglevel error -y -i "$src" -t "$duration" \
    -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=contrast=1.22:brightness=-0.07:saturation=0.62,colorbalance=rs=0.08:gs=-0.02:bs=0.08,vignette=PI/5,setsar=1,fps=30,format=yuv420p" \
    -an -c:v libx264 -preset veryfast -crf 21 "$dst"
done

printf "file '%s'\n" "$WORK/scene_1.mp4" "$WORK/scene_2.mp4" "$WORK/scene_3.mp4" "$WORK/scene_4.mp4" "$WORK/scene_5.mp4" > "$WORK/concat.txt"
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i "$WORK/concat.txt" -c copy "$WORK/picture.mp4"

# Generate an original low-frequency tension bed and layer the narration.
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "anoisesrc=color=pink:sample_rate=48000:duration=55" \
  -f lavfi -i "sine=frequency=47:sample_rate=48000:duration=55" \
  -i "$WORK/narration.wav" -i "$WORK/radio-voice.wav" \
  -filter_complex "[0:a]lowpass=f=420,volume=0.10[a0];[1:a]volume=0.13[a1];[2:a]adelay=700|700,volume=1.0[a2];[3:a]adelay=17000|17000,volume=0.75[a3];[a0][a1][a2][a3]amix=inputs=4:duration=longest:normalize=0,alimiter=limit=0.92[a]" \
  -map "[a]" -t 55 -c:a aac -b:a 192k "$WORK/soundtrack.m4a"

# Keep Pexels attribution with every rendered export. Contributor names are not
# exposed by the direct-download endpoint, so credit the library and link each source.
cat > "$OUT/the-lost-frequency-credits.txt" <<'CREDITS'
Footage provided by Pexels: https://www.pexels.com/
Source clips used:
- https://www.pexels.com/video/11999579/
- https://www.pexels.com/video/38868674/
- https://www.pexels.com/video/15019286/
- https://www.pexels.com/video/15365457/
- https://www.pexels.com/video/8319645/

This is a live-action Pexels-footage technical preview, not an anime production.
No footage is represented as original animation. No YouTube upload is performed.
CREDITS

# The montage is Pexels live-action footage, not generated anime. This workflow
# intentionally does not claim otherwise and does not upload to YouTube.
ffmpeg -hide_banner -loglevel error -y -i "$WORK/picture.mp4" -i "$WORK/soundtrack.m4a" \
  -vf "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='RAAT KE 2 BAJE...':fontcolor=white:fontsize=58:borderw=3:bordercolor=black:x=(w-text_w)/2:y=h*0.12:enable='between(t,0,3)',drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='PEECHHE MAT DEKHNA':fontcolor=white:fontsize=50:borderw=3:bordercolor=black:x=(w-text_w)/2:y=h*0.82:enable='between(t,18,23)',drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='WOH ABHI BHI SUN RAHI HAI':fontcolor=white:fontsize=48:borderw=4:bordercolor=black:x=(w-text_w)/2:y=(h-text_h)/2:enable='between(t,51,55)'" \
  -map 0:v:0 -map 1:a:0 -t 55 -r 30 -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p \
  -c:a aac -b:a 192k -movflags +faststart "$OUT/the-lost-frequency-pexels-cut.mp4"

ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 "$OUT/the-lost-frequency-pexels-cut.mp4"
echo "RENDER_COMPLETE=$OUT/the-lost-frequency-pexels-cut.mp4"
