#!/data/data/com.termux/files/usr/bin/bash
# Simpan user token Facebook tanpa menampilkannya, lalu perbarui Page token.
set -euo pipefail
cd "$(dirname "$0")/.."
printf 'Tempel USER token Facebook (tidak akan terlihat): '
IFS= read -r -s T
printf '\n'
if [ -z "${T:-}" ]; then
  echo "Token kosong — dibatalkan."
  exit 1
fi
printf '%s\n' "$T" > "$HOME/facebook_token"
chmod 600 "$HOME/facebook_token"
unset T
python tool/refresh_token.py
