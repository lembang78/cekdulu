#!/usr/bin/env bash
# CekDulu setup: download VisionPsy2-490M GGUF + build llama.cpp CPU (pinned tag).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p models tools
base="https://huggingface.co/qvac/VisionPsy2-490M-GGUF/resolve/main"
[ -f models/VisionPsy2-490M-q4_k_m-imat.gguf ] || curl -L -o models/VisionPsy2-490M-q4_k_m-imat.gguf "$base/VisionPsy2-490M-q4_k_m-imat.gguf"
[ -f models/mmproj-VisionPsy2-490M-q8.gguf ] || curl -L -o models/mmproj-VisionPsy2-490M-q8.gguf "$base/mmproj-VisionPsy2-490M-q8.gguf"
if [ ! -x tools/llama.cpp/build_cpu/bin/llama-mtmd-cli ]; then
  [ -d tools/llama.cpp/.git ] || git clone --depth 1 --branch b11938 https://github.com/ggml-org/llama.cpp tools/llama.cpp
  cmake -S tools/llama.cpp -B tools/llama.cpp/build_cpu -DCMAKE_BUILD_TYPE=Release \
    -DGGML_CUDA=OFF -DLLAMA_CURL=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_BUILD_TESTS=OFF
  cmake --build tools/llama.cpp/build_cpu --target llama-mtmd-cli -j2
fi
(cd cases && python3 make_cases.py && python3 make_cases2.py && python3 make_cases3.py)
echo "Siap. Jalanin: python3 app/server.py"
