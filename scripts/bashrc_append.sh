# === SophUI Claude Code embedded terminal ===
# Append this block to /home/linaro/.bashrc
#
# Detection logic (all 3 must pass to trigger):
#   1. $SSH_TTY is empty       → not an SSH session
#   2. $TERM != "linux"        → not a raw Linux console
#   3. SophUI process exists    → running inside SophUI's QTermWidget
#
# This ensures normal SSH logins and local console are unaffected.

if [ -z "$SSH_TTY" ] && [ "$TERM" != "linux" ] && pgrep -x SophUI > /dev/null 2>&1; then
    export TERM=xterm-256color
    printf '\033]11;#000035\007'
    printf '\033]10;#FFFFFF\007'
    printf '\033[48;2;0;0;53m\033[38;2;255;255;255m'
    printf '\033[2J\033[H\033[3J'
    cd /data/claude-code-andata-zhenyu || exit 1
    exec bun run dev
fi
