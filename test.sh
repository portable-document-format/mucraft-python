#!/bin/sh
# The smoke test: ./test.sh [FOLDER]
#
# Opens, draws, merges, signs and converts documents with the library that
# MUCRAFT_LIB names, or the one built in ../MuCraft; or, given a folder of
# wheels, with the package that is installed from it. The key that it signs
# with is made here and gone afterwards.
set -e
cd "$(dirname "$0")"
python=${PYTHON:-python3}
case "$(uname -s)" in
    Darwin) name=libmucraft.dylib ;;
    MINGW* | MSYS*) name=mucraft.dll ;;
    *) name=libmucraft.so ;;
esac
T=$(mktemp -d)
trap 'rm -r "$T"' EXIT
# Programs of Windows do not know the folders of its shell.
export MSYS_NO_PATHCONV=1
command -v cygpath >/dev/null && T=$(cygpath -m "$T")
if [ -n "$1" ]; then
    unset MUCRAFT_LIB
    $python -m venv "$T/venv"
    python=$(ls "$T"/venv/bin/python "$T"/venv/Scripts/python.exe 2>/dev/null || true)
    "$python" -m pip install -q --disable-pip-version-check --no-index --find-links "$1" mucraft
else
    export MUCRAFT_LIB="${MUCRAFT_LIB:-$PWD/../MuCraft/target/release/$name}"
    [ -f "$MUCRAFT_LIB" ] || { echo "no $MUCRAFT_LIB: cargo build --release -p mucraft-capi, in MuCraft"; exit 1; }
fi
openssl req -x509 -newkey rsa:2048 -nodes -keyout "$T/key" -out "$T/crt" -days 2 -subj "/CN=MuCraft Smoke Test" 2>/dev/null
openssl pkcs12 -export -inkey "$T/key" -in "$T/crt" -out "$T/me.p12" -passout pass:secret
"$python" tests/smoke.py "$T/me.p12" secret
