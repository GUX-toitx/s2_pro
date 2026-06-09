#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=== Installing system dependencies ==="
sudo apt-get update
sudo apt-get install -y build-essential cmake git wget curl

echo "=== Installing NVIDIA driver ==="
if ! nvidia-smi &>/dev/null; then
    sudo apt-get install -y nvidia-driver-570
    echo "NVIDIA driver installed. Please reboot and re-run this script."
    exit 0
fi

echo "=== Installing Vulkan + CUDA SDK ==="
sudo apt-get install -y vulkan-tools libvulkan-dev glslc spirv-headers libasio-dev libcublas-12-8 libcublas-dev-12-8

echo "=== Installing CUDA Toolkit ==="
if ! command -v nvcc &>/dev/null; then
    if [ ! -f /usr/local/cuda/bin/nvcc ]; then
        wget -q https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2404/x86_64/cuda-keyring_1.1-1_all.deb
        sudo dpkg -i cuda-keyring_1.1-1_all.deb && rm cuda-keyring_1.1-1_all.deb
        sudo apt-get update
        sudo apt-get install -y cuda-toolkit-12-8
    fi
fi
export PATH=/usr/local/cuda/bin:$PATH

echo "=== Building s2.cpp (Vulkan + CUDA) ==="
if [ ! -d "s2.cpp" ]; then
    git clone --recurse-submodules --depth 1 https://github.com/rodrigomatta/s2.cpp.git
fi
cd s2.cpp
git submodule update --init --recursive

# Apply CUDA kernel fixes (conv-transpose-1d, conv2d-dw)
if [ -f "$SCRIPT_DIR/ggml-cuda-fixes.patch" ]; then
    cd ggml
    git checkout -- .
    git apply "$SCRIPT_DIR/ggml-cuda-fixes.patch"
    cd ..
fi

rm -rf build
cmake -B build -DCMAKE_BUILD_TYPE=Release -DS2_VULKAN=ON -DS2_CUDA=ON
cmake --build build --parallel $(nproc)
cd "$SCRIPT_DIR"

echo "=== Downloading s2-pro Q4_K_M GGUF model ==="
mkdir -p models
[ -f models/s2-pro-q4_k_m.gguf ] || wget --show-progress -O models/s2-pro-q4_k_m.gguf \
    "https://huggingface.co/rodrigomt/s2-pro-gguf/resolve/main/s2-pro-q4_k_m.gguf"

echo "=== Adding env to ~/.bashrc ==="
grep -q '/usr/local/cuda/bin' ~/.bashrc 2>/dev/null || echo 'export PATH=/usr/local/cuda/bin:$PATH' >> ~/.bashrc

echo ""
echo "=== Done ==="
echo ""
echo "Run TTS (Vulkan, best speed ~RTF 1.16):"
echo "  ./s2.cpp/build/s2 -m ./models/s2-pro-q4_k_m.gguf -v 0 --codec-follow-backend --stream-file --stream-decode-stride 4 -t ./s2.cpp/tokenizer.json -text \"Hello world\" -o output.wav"
echo ""
echo "Run server:"
echo "  ./s2.cpp/build/s2 -m ./models/s2-pro-q4_k_m.gguf -v 0 --codec-follow-backend -t ./s2.cpp/tokenizer.json --server --port 8081"
echo ""
echo "Test server:"
echo "  curl -X POST http://localhost:8081/v1/tts -H 'Content-Type: application/json' -d '{\"text\":\"Hello world\",\"format\":\"wav\"}' -o output.wav"
