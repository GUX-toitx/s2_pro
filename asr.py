#!/usr/bin/env python3.11
"""ASR: MP3 to text using whisper-large-v3-turbo"""

import argparse
import sys
from pathlib import Path

import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline


def main():
    parser = argparse.ArgumentParser(description="ASR with whisper-large-v3-turbo")
    parser.add_argument("input", help="Input MP3/WAV file")
    parser.add_argument("-o", "--output", help="Output text file (default: stdout)")
    parser.add_argument("--language", "-l", default=None, help="Language code (e.g. ja, vi, en). Auto-detect if not set")
    parser.add_argument("--srt", action="store_true", help="Output SRT format")
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    model_id = "openai/whisper-large-v3-turbo"

    print(f"Loading model: {model_id} on {device}...", file=sys.stderr)

    model = AutoModelForSpeechSeq2Seq.from_pretrained(
        model_id, torch_dtype=dtype, low_cpu_mem_usage=True
    ).to(device)
    processor = AutoProcessor.from_pretrained(model_id)

    generate_kwargs = {}
    if args.language:
        generate_kwargs["language"] = args.language

    pipe = pipeline(
        "automatic-speech-recognition",
        model=model,
        tokenizer=processor.tokenizer,
        feature_extractor=processor.feature_extractor,
        torch_dtype=dtype,
        device=device,
        return_timestamps=True if args.srt else False,
    )

    print(f"Transcribing: {args.input}", file=sys.stderr)
    result = pipe(args.input, generate_kwargs=generate_kwargs)

    if args.srt:
        output = format_srt(result["chunks"])
    else:
        output = result["text"]

    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"Saved: {args.output}", file=sys.stderr)
    else:
        print(output)


def format_srt(chunks):
    lines = []
    for i, chunk in enumerate(chunks, 1):
        start = format_timestamp(chunk["timestamp"][0])
        end = format_timestamp(chunk["timestamp"][1])
        text = chunk["text"].strip()
        lines.append(f"{i}\n{start} --> {end}\n{text}\n")
    return "\n".join(lines)


def format_timestamp(seconds):
    if seconds is None:
        seconds = 0
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


if __name__ == "__main__":
    main()
