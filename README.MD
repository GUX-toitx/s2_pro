pip install -r requirements.txt
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124

# Text thường
python3.11 asr.py input.mp3 -l ja -o output.txt

# Output SRT
python3.11 asr.py input.mp3 -l ja --srt -o output.srt

# Tạo giọng
./s2.cpp/build/s2 -m ./models/s2-pro-q8_0.gguf -v 0 --codec-follow-backend \
  -t ./s2.cpp/tokenizer.json \
  -pa ref_jp_sport.wav -pt "そして前半13分キャプテンマークを巻きこの試合を全うして見せた吉田は腕に巻かれてキャプテンマークを後半遠藤渡へ託し伊藤裕樹と交代する形でピッチを後にするのですがこの時アイスランドの選手たちも花道を作って吉田を見送りますまさに国境を越えて日本のレジェンドを共に見送る姿は感慨深いものになりましたが" \
  --save-voice --voice jp_sport \
  -text "テスト" \
  -o /dev/null

# Chạy TTS
source venv/bin/activate
python3.11 tts_srt.py JP.srt --voice jp_sport  --merge

