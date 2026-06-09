pip install -r requirements.txt
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124

# Text thường
python3.11 asr.py input.mp3 -l ja -o output.txt

# Output SRT
python3.11 asr.py input.mp3 -l ja --srt -o output.srt
