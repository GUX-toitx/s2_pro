#!/bin/bash
# Test all emotion tags with Japanese text
set -e
cd "$(dirname "${BASH_SOURCE[0]}")"

MODEL="./models/s2-pro-q8_0.gguf"
COMMON="./s2.cpp/build/s2 -m $MODEL -v 0 --codec-follow-backend -t ./s2.cpp/tokenizer.json --voice myvoice -max-tokens 2048 --min-tokens-before-end 100"

mkdir -p samples_jp

echo "=== Generating Japanese emotion samples ==="

$COMMON -text "[warm tone] 今日はとても良い天気ですね。一緒に散歩しませんか。" -o samples_jp/01_warm.wav
echo "[01] warm tone - done"

$COMMON -text "[soft whisper] 静かに、みんな寝ているから。秘密だよ。" -o samples_jp/02_whisper.wav
echo "[02] soft whisper - done"

$COMMON -text "[excited tone] やった！試験に合格した！信じられない！" -o samples_jp/03_excited.wav
echo "[03] excited tone - done"

$COMMON -text "[enthusiastic] 新しいプロジェクトを始めましょう！きっと素晴らしいものになります！" -o samples_jp/04_enthusiastic.wav
echo "[04] enthusiastic - done"

$COMMON -text "[emotional] あの日のことを思い出すと、今でも胸が熱くなります。" -o samples_jp/05_emotional.wav
echo "[05] emotional - done"

$COMMON -text "[gentle] 大丈夫だよ。心配しないで。私がそばにいるから。" -o samples_jp/06_gentle.wav
echo "[06] gentle - done"

$COMMON -text "[sad tone] もう会えないなんて、信じたくない。さよなら。" -o samples_jp/07_sad.wav
echo "[07] sad tone - done"

$COMMON -text "[serious] この問題について、真剣に考える必要があります。" -o samples_jp/08_serious.wav
echo "[08] serious - done"

$COMMON -text "[calm] 深呼吸して、リラックスしましょう。すべてうまくいきます。" -o samples_jp/09_calm.wav
echo "[09] calm - done"

$COMMON -text "[laughing] あはは、それ本当に面白い！もう一回言って！" -o samples_jp/10_laughing.wav
echo "[10] laughing - done"

$COMMON -text "[giggles] えへへ、ちょっと恥ずかしいけど、嬉しい。" -o samples_jp/11_giggles.wav
echo "[11] giggles - done"

$COMMON -text "[smiling tone] ありがとう、あなたのおかげで今日は最高の一日でした。" -o samples_jp/12_smiling.wav
echo "[12] smiling tone - done"

$COMMON -text "[dramatic] 運命の扉が今、開かれる。もう後戻りはできない！" -o samples_jp/13_dramatic.wav
echo "[13] dramatic - done"

$COMMON -text "[angry] 許せない！どうしてそんなことができるの！" -o samples_jp/14_angry.wav
echo "[14] angry - done"

$COMMON -text "[fearful] 何か聞こえた…誰かいるの？怖い…" -o samples_jp/15_fearful.wav
echo "[15] fearful - done"

$COMMON -text "[surprised] えっ！本当に？まさか！信じられない！" -o samples_jp/16_surprised.wav
echo "[16] surprised - done"

$COMMON -text "今日はとても良い天気ですね。一緒に散歩しませんか。" -o samples_jp/00_neutral.wav
echo "[00] neutral (no tag) - done"

echo ""
echo "=== All done! Samples in ./samples_jp/ ==="
ls -la samples_jp/
