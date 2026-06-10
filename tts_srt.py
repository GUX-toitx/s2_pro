#!/usr/bin/env python3
"""TTS from SRT file with Japanese text preprocessing (name → hiragana via NER)"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

try:
    import spacy
    import pykakasi
    from japanese_personal_name_dataset import load_dataset
except ImportError:
    print("Install: pip install spacy ginza ja-ginza pykakasi japanese-personal-name-dataset", file=sys.stderr)
    sys.exit(1)


# Custom name readings dictionary: kanji → hiragana
# Full names and short names
NAME_DICT = {
    # Goalkeepers
    "鈴木彩艶": "すずきざいおん",
    "大迫敬介": "おおさこけいすけ",
    "早川友基": "はやかわともき",
    # Defenders
    "菅原由勢": "すがわらゆきなり",
    "冨安健洋": "とみやすたけひろ",
    "板倉滉": "いたくらこう",
    "伊藤洋輝": "いとうひろき",
    "渡辺剛": "わたなべつよし",
    "谷口彰悟": "たにぐちしょうご",
    "瀬古歩夢": "せこあゆむ",
    "長友佑都": "ながともゆうと",
    "鈴木準弥": "すずきじゅんや",
    # Midfielders
    "遠藤航": "えんどうわたる",
    "佐野海舟": "さのかいしゅう",
    "田中碧": "たなかあお",
    "鎌田大地": "かまただいち",
    "堂安律": "どうあんりつ",
    "伊東純也": "いとうじゅんや",
    "久保建英": "くぼたけふさ",
    "中村敬斗": "なかむらけいと",
    # Forwards
    "小川航基": "おがわこうき",
    "塩貝健人": "しおがいけんと",
    "鈴木唯人": "すずきゆいと",
    "後藤啓介": "ごとうけいすけ",
    "上田綺世": "うえだあやせ",
    "小川諒也": "おがわりょうや",
    "前田大然": "まえだだいぜん",
    # Manager
    "森保一": "もりやすはじめ",
    # Other players
    "三笘薫": "みとまかおる",
    "南野拓実": "みなみのたくみ",
    "浅野拓磨": "あさのたくま",
    "古橋亨梧": "ふるはしきょうご",
    # Short name references (surname only)
    "鈴木": "すずき",
    "久保": "くぼ",
    "遠藤": "えんどう",
    "鎌田": "かまた",
    "伊藤": "いとう",
    "森保": "もりやす",
    "佐野": "さの",
    "板倉": "いたくら",
    "冨安": "とみやす",
    "堂安": "どうあん",
    "菅原": "すがわら",
    "谷口": "たにぐち",
    "瀬古": "せこ",
    "渡辺": "わたなべ",
    "長友": "ながとも",
    "大迫": "おおさこ",
    "田中": "たなか",
    "上田": "うえだ",
    "中村": "なかむら",
    "前田": "まえだ",
    "後藤": "ごとう",
    "塩貝": "しおがい",
    "小川": "おがわ",
}


PERSON_BLACKLIST = {"盟主", "監督", "選手", "旗手", "識者", "専門家", "サポーター", "ゴールキーパー", "ディフェンダー", "ミッドフィルダー", "フォワード"}


def kata_to_hira(text: str) -> str:
    """Convert katakana to hiragana."""
    return "".join(
        chr(ord(c) - 0x60) if "\u30a1" <= c <= "\u30f6" else c
        for c in text
    )


class NameResolver:
    """Resolve kanji name → hiragana using NAME_DICT + japanese-personal-name-dataset + GiNZA fallback."""

    def __init__(self, nlp):
        self.nlp = nlp
        print("Loading japanese-personal-name-dataset...", file=sys.stderr)
        man, woman, last = load_dataset(kind="opti", include_last_names=True)
        # Build reverse lookup: kanji → hiragana for first names
        self._first: dict[str, str] = {}
        for reading, data in {**man, **woman}.items():
            for kanji in data.get("kanji", []):
                if kanji and kanji not in self._first:
                    self._first[kanji] = reading
        # last names: kanji → hiragana
        self._last: dict[str, str] = {
            kanji: data["reading"] for kanji, data in last.items()
        }

    def resolve(self, name: str) -> str | None:
        """Try to resolve name kanji → hiragana. Returns None if cannot resolve."""
        # 1. Check full name in NAME_DICT
        if name in NAME_DICT:
            return NAME_DICT[name]

        # 2. Try to split into last + first using last name dict
        # Only split if last name length >= 2 to avoid single-char false matches
        for ln_len in range(min(4, len(name)), 1, -1):
            last_part = name[:ln_len]
            first_part = name[ln_len:]
            if last_part in self._last and first_part:
                last_reading = self._last[last_part]
                # Try first name dict
                if first_part in self._first:
                    return last_reading + self._first[first_part]
                # Fallback: GiNZA morphology for first name
                first_reading = get_reading_from_nlp(first_part, self.nlp)
                return last_reading + first_reading

        # 3. Full GiNZA morphology fallback
        return get_reading_from_nlp(name, self.nlp)


def get_reading_from_nlp(name: str, nlp) -> str:
    """Get hiragana reading from GiNZA morphological analysis (fallback)."""
    doc = nlp(name)
    readings = []
    for token in doc:
        r = token.morph.get("Reading")
        if r:
            readings.append(r[0])
        else:
            readings.append(token.text)
    return kata_to_hira("".join(readings))


def preprocess_japanese(text: str, kakasi, resolver: NameResolver = None, use_furigana_all: bool = False) -> str:
    """Preprocess Japanese text: detect names via NER and replace with hiragana."""
    # Step 1: Replace known names from NAME_DICT (longest first)
    for kanji, reading in sorted(NAME_DICT.items(), key=lambda x: len(x[0]), reverse=True):
        text = text.replace(kanji, reading + "、")
    # Clean up double pauses
    text = re.sub(r'、+', '、', text)
    text = re.sub(r'、([\u3002！？])', r'\1', text)

    # Step 2: NER detect remaining person names
    if resolver:
        doc = resolver.nlp(text)
        replacements = []
        for ent in doc.ents:
            if ent.label_ != "Person":
                continue
            if ent.text in PERSON_BLACKLIST:
                continue
            if re.match(r'^[\u3040-\u309f\u30a0-\u30ff]+$', ent.text):
                continue
            reading = resolver.resolve(ent.text)
            if reading:
                replacements.append((ent.text, reading))
        for kanji, reading in sorted(replacements, key=lambda x: len(x[0]), reverse=True):
            text = text.replace(kanji, reading + "、")

    # Step 3: Optionally convert all remaining kanji
    if use_furigana_all:
        result = kakasi.convert(text)
        text = "".join([item["hira"] for item in result])

    return text


def parse_srt(srt_path: str) -> list[str]:
    """Parse SRT file and extract text lines."""
    content = Path(srt_path).read_text(encoding="utf-8")
    content = content.replace("\r\n", "\n")

    lines = []
    for line in content.split("\n"):
        line = line.strip()
        if not line:
            continue
        if re.match(r"^\d+$", line):
            continue
        if re.match(r"^\d{2}:\d{2}:\d{2}", line):
            continue
        # Remove spaces (Japanese doesn't use them)
        line = line.replace(" ", "")
        lines.append(line)
    return lines


def run_tts(text: str, output_path: str, voice: str, model: str, script_dir: str):
    """Run s2.cpp TTS."""
    cmd = [
        f"{script_dir}/s2.cpp/build/s2",
        "-m", model,
        "-v", "0",
        "--codec-follow-backend",
        "-t", f"{script_dir}/s2.cpp/tokenizer.json",
        "--voice", voice,
        "--voice-dir", f"{script_dir}/voices",
        "-max-tokens", "2048",
        "--min-tokens-before-end", "80",
        "-text", text,
        "-o", output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0


def merge_wavs(wav_files: list[str], output_path: str):
    """Merge WAV files using sox."""
    cmd = ["sox"] + wav_files + [output_path]
    subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser(description="TTS from SRT with Japanese preprocessing")
    parser.add_argument("srt", help="Input SRT file")
    parser.add_argument("--voice", default="jp_sport", help="Voice profile (default: jp_sport)")
    parser.add_argument("--model", default="q8", choices=["q4", "q8"], help="Model quantization (default: q8)")
    parser.add_argument("--split", action="store_true", help="Output separate WAV per line")
    parser.add_argument("--merge", action="store_true", help="Output single merged WAV (default)")
    parser.add_argument("--furigana-all", action="store_true", help="Convert ALL kanji to hiragana")
    parser.add_argument("--dry-run", action="store_true", help="Show processed text without running TTS")
    args = parser.parse_args()

    if not args.split:
        args.merge = True

    script_dir = str(Path(__file__).parent.resolve())
    model_map = {
        "q4": f"{script_dir}/models/s2-pro-q4_k_m.gguf",
        "q8": f"{script_dir}/models/s2-pro-q8_0.gguf",
    }
    model = model_map[args.model]

    # Init kakasi and NER
    kakasi = pykakasi.kakasi()
    print("Loading NER model (ja_ginza)...", file=sys.stderr)
    nlp = spacy.load("ja_ginza", exclude=["compound_splitter"])
    resolver = NameResolver(nlp)

    # Parse SRT
    lines = parse_srt(args.srt)
    print(f"Parsed {len(lines)} lines from {args.srt}")
    print(f"Voice: {args.voice} | Model: {args.model} | Mode: {'split' if args.split else 'merge'}")

    # Preprocess
    processed = []
    for line in lines:
        p = preprocess_japanese(line, kakasi, resolver=resolver, use_furigana_all=args.furigana_all)
        processed.append(p)

    if args.dry_run:
        print("\n=== Processed text ===")
        for i, (orig, proc) in enumerate(zip(lines, processed), 1):
            if orig != proc:
                print(f"[{i:04d}] {orig}")
                print(f"    → {proc}")
            else:
                print(f"[{i:04d}] {orig}")
        return

    # Generate TTS
    basename = Path(args.srt).stem
    outdir = Path(script_dir) / "tts_output" / basename
    outdir.mkdir(parents=True, exist_ok=True)

    wav_files = []
    for i, text in enumerate(processed, 1):
        num = f"{i:04d}"
        outfile = str(outdir / f"{num}.wav")

        if Path(outfile).exists():
            print(f"[{num}/{len(processed)}] Skip (exists)")
            wav_files.append(outfile)
            continue

        print(f"[{num}/{len(processed)}] {text}")
        ok = run_tts(text, outfile, args.voice, model, script_dir)
        if ok and Path(outfile).exists():
            wav_files.append(outfile)
        else:
            print(f"  ⚠ Failed")

    # Output
    if args.merge and wav_files:
        merged = str(Path(script_dir) / "tts_output" / f"{basename}.wav")
        print(f"\nMerging {len(wav_files)} files...")
        merge_wavs(wav_files, merged)
        print(f"Done: {merged}")
    else:
        print(f"\nDone: {len(wav_files)} files in {outdir}/")


if __name__ == "__main__":
    main()
