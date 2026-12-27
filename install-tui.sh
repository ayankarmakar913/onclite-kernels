#!/usr/bin/env bash
# Auto-installer for Hyperion Control Termux TUI (hyperion_ctl.py)
# Usage (run in Termux as normal non-root user):
#   curl -fsSL https://raw.githubusercontent.com/ayankarmakar913/onclite-kernels/main/install-tui.sh | bash

set -euo pipefail

RAW_URL="https://raw.githubusercontent.com/ayankarmakar913/onclite-kernels/main/hyperion_ctl.py"
INSTALL_DIR="$HOME/hyperion-ctl"
TARGET="$INSTALL_DIR/hyperion_ctl.py"

if [ "$(id -u)" -eq 0 ]; then
    echo "Warning: Running this installer as root is not recommended." >&2
    echo "         Run it as your normal Termux user so ~/hyperion-ctl and pkg work properly." >&2
fi

if ! command -v curl >/dev/null 2>&1; then
    echo "Error: curl is not installed. Run (as non-root Termux user):" >&2
    echo "  pkg update && pkg install curl" >&2
    exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 is not installed. Run (as non-root Termux user):" >&2
    echo "  pkg update && pkg install python" >&2
    exit 1
fi

mkdir -p "$INSTALL_DIR"
TMP_FILE="$(mktemp "$INSTALL_DIR/.hyperion_ctl.XXXXXX")"
trap 'rm -f "$TMP_FILE"' EXIT

echo "Downloading hyperion_ctl.py -> $TARGET"
curl -fsSL "$RAW_URL" -o "$TMP_FILE"
chmod +x "$TMP_FILE"
mv -f "$TMP_FILE" "$TARGET"
trap - EXIT

python3 -m py_compile "$TARGET"

# Install convenient `hyperion-ctl` command (or fall back to ~/.bashrc alias).
PREFIX_BIN="${PREFIX:-/data/data/com.termux/files/usr}/bin"
WRAPPER="$PREFIX_BIN/hyperion-ctl"
CMD_INSTALLED=""

if [ -d "$PREFIX_BIN" ] && [ -w "$PREFIX_BIN" ]; then
    cat > "$WRAPPER" <<EOF
#!/usr/bin/env bash
exec su -c "python3 \"$TARGET\""
EOF
    chmod +x "$WRAPPER"
    CMD_INSTALLED="launcher ($WRAPPER)"
else
    BASHRC="$HOME/.bashrc"
    ALIAS_LINE="alias hyperion-ctl='su -c \"python3 $TARGET\"'"
    touch "$BASHRC"
    if ! grep -Fq "alias hyperion-ctl=" "$BASHRC"; then
        printf '\n# Hyperion Kernel Termux TUI\n%s\n' "$ALIAS_LINE" >> "$BASHRC"
    fi
    CMD_INSTALLED="alias in $BASHRC (restart Termux or run: source ~/.bashrc)"
fi

echo ""
echo "Installed Hyperion Control TUI:"
echo "  Script  : $TARGET"
echo "  Command : $CMD_INSTALLED"
echo ""
echo "Run it with:"
echo "  hyperion-ctl"
echo "or directly:"
echo "  su -c \"python3 ~/hyperion-ctl/hyperion_ctl.py\""

# Check optional filesystem helper packages and remind non-root install if missing.
MISSING_PKGS=""
check_helper() {
    local bin="$1" pkg="$2"
    if ! command -v "$bin" >/dev/null 2>&1; then
        case " $MISSING_PKGS " in
            *" $pkg "*) ;;
            *) MISSING_PKGS="${MISSING_PKGS:+$MISSING_PKGS }$pkg" ;;
        esac
    fi
}

check_helper "ntfs-3g"    "ntfs-3g"
check_helper "mkfs.exfat" "exfatprogs"
check_helper "mkfs.vfat"  "dosfstools"
check_helper "mkfs.ext4"  "e2fsprogs"
check_helper "blkid"      "util-linux"
check_helper "mount.cifs" "cifs-utils"

if [ -n "$MISSING_PKGS" ]; then
    echo ""
    echo "Optional filesystem helpers not found."
    echo "To install them, run as your regular non-root Termux user:"
    echo "  pkg install $MISSING_PKGS"
    echo "(btrfs-progs, hfsprogs, and nfs-utils are optional if available.)"
fi
