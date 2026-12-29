#!/usr/bin/env bash
# Local (Nikaos): 30 minutes after the picker is closed, delete everything the
# online search left on disk, including previewed wallpapers never downloaded.
#   search_cleanup.sh arm | disarm | boot | run | new | previews
DELAY=1800
UNIT=nikaos-search-clean
CACHE="${XDG_CACHE_HOME:-${HOME:?}/.cache}/serpantinum/wallpaper"
RUN="${XDG_RUNTIME_DIR:+$XDG_RUNTIME_DIR/serpantinum/wallpaper}"
MARKER="$CACHE/search_left"
SELF="$(realpath "$0")"
SHELL_QML="$(dirname "$SELF")/../../quickshell/Shell.qml"

stop_timer() {
    systemctl --user stop "$UNIT.timer" 2>/dev/null
}

start_timer() {
    stop_timer
    systemd-run --user --quiet --collect --unit="$UNIT" --on-active="$1s" \
        bash "$SELF" run
}

empty_dir() {
    [ -d "$1" ] && find "$1/" -maxdepth 1 -type f -delete
}

screen_names() {
    hyprctl monitors -j 2>/dev/null | python3 -c 'import json,sys
for m in json.load(sys.stdin): print(m["name"])' 2>/dev/null
}

shell_ipc() {
    quickshell -p "$SHELL_QML" ipc call wallpaper "$@" 2>/dev/null
}

# Screens still showing a preview that is about to be deleted turn black.
blacken_previews() {
    local black="$CACHE/black.png" screen
    for screen in $(screen_names); do
        case "$(shell_ipc getWallpaperPath "$screen")" in
            "$CACHE/preview/"*)
                [ -f "$black" ] || magick -size 64x64 xc:black "$black"
                shell_ipc setWallpaper "$screen" "$black" fade ;;
        esac
    done
}

# A previewed wallpaper lasts only while it is on a screen.
drop_old_previews() {
    local screens screen used=""
    screens=$(screen_names)
    [ -n "$screens" ] || return
    for screen in $screens; do
        local path
        path=$(shell_ipc getWallpaperPath "$screen") || return
        # Not known yet (shell starting): delete nothing.
        [ -n "$path" ] || return
        used+="$path"$'\n'
    done
    local file
    for file in "$CACHE/preview/"*; do
        [ -f "$file" ] || continue
        # A partial file is kept only while its download (pid in the name) runs.
        if [[ "$file" =~ \.(part|conv)\.([0-9]+) ]]; then
            kill -0 "${BASH_REMATCH[2]}" 2>/dev/null && continue
        fi
        grep -qxF -- "$file" <<<"$used" || rm -f -- "$file"
    done
}

case "$1" in
    arm)
        mkdir -p "$CACHE" && touch "$MARKER"
        start_timer "$DELAY" ;;
    new | previews)
        drop_old_previews ;;
    disarm)
        stop_timer
        rm -f -- "$MARKER" ;;
    boot)
        # The timer does not survive a reboot: set it again for what is left.
        [ -f "$MARKER" ] || exit 0
        left=$(( DELAY - ($(date +%s) - $(stat -c %Y "$MARKER")) ))
        start_timer "$(( left > 60 ? left : 60 ))" ;;
    run)
        [ -f "$MARKER" ] || exit 0
        pkill -TERM -f "[s]earch_worker.py"
        blacken_previews
        empty_dir "$CACHE/preview"
        empty_dir "$CACHE/search_thumbs_disk"
        empty_dir "$CACHE/search_thumbs"
        empty_dir "$CACHE/search_offsets"
        empty_dir "$CACHE/search_clips"
        rm -f -- "$CACHE/search_state.json" "$CACHE/search_map.txt" "$MARKER"
        [ -n "$RUN" ] && rm -f -- "$RUN/search_meta.json" "$RUN/search_map.txt" ;;
esac
