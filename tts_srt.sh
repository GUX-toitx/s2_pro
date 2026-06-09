#!/bin/bash
# TTS from SRT file using s2.cpp
# Usage: ./tts_srt.sh <srt_file> [--voice <name>] [--split|--merge] [--model <q4|q8>]
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Defaults
VOICE="ja_voice"
MODE="merge"
MODEL="./models/s2-pro-q4_k_m.gguf"
SRT_FILE=""

# Parse args
while [[ $# -gt 0 ]]; do
    case "$1" in
        --voice) VOICE="$2"; shift 2;;
        --split) MODE="split"; shift;;
        --merge) MODE="merge"; shift;;
        --model)
            case "$2" in
                q4) MODEL="./models/s2-pro-q4_k_m.gguf";;
                q8) MODEL="./models/s2-pro-q8_0.gguf";;
                *) MODEL="$2";;
            esac
            shift 2;;
        -*) echo "Unknown option: $1"; exit 1;;
        *) SRT_FILE="$1"; shift;;
    esac
done

if [ -z "$SRT_FILE" ] || [ ! -f "$SRT_FILE" ]; then
    echo "Usage: $0 <srt_file> [--voice <name>] [--split|--merge] [--model <q4|q8>]"
    echo ""
    echo "Options:"
    echo "  --voice <name>   Voice profile name (default: ja_voice)"
    echo "  --split          Output separate WAV per subtitle line"
    echo "  --merge          Output single merged WAV (default)"
    echo "  --model <q4|q8>  Model to use (default: q4)"
    exit 1
fi

BASENAME="$(basename "$SRT_FILE" .srt)"
OUTDIR="./tts_output/${BASENAME}"
mkdir -p "$OUTDIR"

S2="./s2.cpp/build/s2"
S2_ARGS="-m $MODEL -v 0 --codec-follow-backend -t ./s2.cpp/tokenizer.json --voice $VOICE -max-tokens 2048 --min-tokens-before-end 80"

# Parse SRT: extract text lines (remove spaces for Japanese)
echo "=== Parsing $SRT_FILE ==="
mapfile -t LINES < <(sed 's/\r//' "$SRT_FILE" | awk '
    /^[0-9]+$/ { next }
    /^[0-9]{2}:[0-9]{2}:[0-9]{2}/ { next }
    /^[[:space:]]*$/ { next }
    { gsub(/ /, ""); print }
')

TOTAL=${#LINES[@]}
echo "Found $TOTAL subtitle lines"
echo "Voice: $VOICE | Model: $MODEL | Mode: $MODE"
echo ""

# Generate TTS for each line
for i in "${!LINES[@]}"; do
    NUM=$(printf "%04d" $((i+1)))
    TEXT="${LINES[$i]}"
    OUTFILE="$OUTDIR/${NUM}.wav"

    if [ -f "$OUTFILE" ]; then
        echo "[$NUM/$TOTAL] Skip (exists): $TEXT"
        continue
    fi

    echo "[$NUM/$TOTAL] $TEXT"
    $S2 $S2_ARGS -text "$TEXT" -o "$OUTFILE" 2>/dev/null

    if [ ! -f "$OUTFILE" ]; then
        echo "  ⚠ Failed, skipping"
    fi
done

echo ""

if [ "$MODE" = "merge" ]; then
    echo "=== Merging audio ==="
    MERGED="./tts_output/${BASENAME}.wav"

    # Create file list for sox
    FILES=$(find "$OUTDIR" -name "*.wav" | sort)
    sox $FILES "$MERGED"

    echo "Done: $MERGED"
    echo "Duration: $(soxi -D "$MERGED" 2>/dev/null)s"
else
    echo "Done: individual files in $OUTDIR/"
    ls "$OUTDIR"/*.wav | wc -l | xargs -I{} echo "{} files generated"
fi
