#!/usr/bin/env bash
# Review model in an isolated GitHub Actions runner. Do not source this script.
set -euo pipefail
test "$GITHUB_ACTIONS" = true
test "$RUNNER_OS" = Linux && test "$RUNNER_ARCH" = X64
root="$(mktemp -d "$RUNNER_TEMP/ccn-analysis.XXXXXX")"
cd "$root"
fetch() {
  curl --proto '=https' --proto-redir '=https' --retry 2 -fsSL --connect-timeout 15 --max-time 420 "$1" -o "$2"
  printf '%s  %s\n' "$3" "$2" | sha256sum --check -
}
fetch 'https://github.com/ggml-org/llama.cpp/releases/download/b8500/llama-b8500-bin-ubuntu-x64.tar.gz' runtime.tar.gz \
  f143ec751cc9cb5b2276305dd7264d02d95cb8f825e1b914a18d8cc08f1a0039
tar --extract --gzip --file runtime.tar.gz --strip-components=1 --no-same-owner
test -x ./llama-server
LD_LIBRARY_PATH="$root" ./llama-server --version
if [[ "${REVIEW_MODE:-screen}" == focus ]]; then
  # llama.cpp opens both adjacent GGUF files from part one. Never silently use the first-pass model.
  prefix='https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/resolve/bb5d59e06d9551d752d08b292a50eb208b07ab1f/qwen2.5-7b-instruct-q4_k_m'
  fetch "$prefix-00001-of-00002.gguf" model-00001-of-00002.gguf \
    dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db
  fetch "$prefix-00002-of-00002.gguf" model-00002-of-00002.gguf \
    539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a
else
  fetch 'https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf' model.gguf \
    6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e
fi
printf 'CCN_ANALYSIS_DIR=%s\n' "$root" >> "$GITHUB_ENV"
