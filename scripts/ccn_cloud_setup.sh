#!/usr/bin/env bash
# Optional model in an isolated GitHub Actions runner. Do not source this script.
set -euo pipefail
test "$GITHUB_ACTIONS" = true
test "$RUNNER_OS" = Linux && test "$RUNNER_ARCH" = X64
root="$(mktemp -d "$RUNNER_TEMP/ccn-analysis.XXXXXX")"
cd "$root"
fetch() {
  curl --proto '=https' --proto-redir '=https' --retry 2 -fsSL --connect-timeout 15 --max-time 180 "$1" -o "$2"
  printf '%s  %s\n' "$3" "$2" | sha256sum --check -
}
fetch 'https://github.com/ggml-org/llama.cpp/releases/download/b8500/llama-b8500-bin-ubuntu-x64.tar.gz' runtime.tar.gz \
  f143ec751cc9cb5b2276305dd7264d02d95cb8f825e1b914a18d8cc08f1a0039
tar --extract --gzip --file runtime.tar.gz --strip-components=1 --no-same-owner
test -x ./llama-completion
LD_LIBRARY_PATH="$root" ./llama-completion --version
fetch 'https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf' model.gguf \
  6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e
printf 'CCN_ANALYSIS_DIR=%s\n' "$root" >> "$GITHUB_ENV"
