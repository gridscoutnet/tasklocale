#!/bin/sh
set -eu

usage() {
    printf 'Usage: %s [--lang CODE] [--bin-dir DIR] [--no-translation]\n' "${0##*/}"
    printf 'Languages: eo fr it ru es\n'
    printf 'Bin directory: any writable directory (default: ~/bin)\n'
}

unset lang bin_dir
translation=yes
while [ "$#" -gt 0 ]; do
    case $1 in
        --lang|—lang|--bin-dir)
            if [ "$#" -lt 2 ]; then
                usage >&2
                exit 2
            fi
            case $1 in
                --bin-dir) bin_dir=$2 ;;
                *) lang=$2 ;;
            esac
            shift
            ;;
        --lang=*|—lang=*) lang=${1#*=} ;;
        --bin-dir=*) bin_dir=${1#*=} ;;
        --no-translation) translation=no ;;
        --help|-h) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done

if [ "${lang+x}" != x ]; then
    printf 'Language (eo fr it ru es): ' >&2
    if ! IFS= read -r lang; then
        printf '\nNo language selected.\n' >&2
        exit 1
    fi
fi

case $lang in
    eo) set -- tasko ;;
    fr) set -- tâche tache ;;
    it) set -- dafare ;;
    ru) set -- задача zadacha ;;
    es) set -- tarea ;;
    *) printf 'Unknown language: %s\n' "$lang" >&2; usage >&2; exit 2 ;;
esac

if [ "${bin_dir+x}" != x ]; then
    printf 'Bin directory [~/bin]: ' >&2
    if ! IFS= read -r bin_dir; then
        printf '\nNo bin directory selected.\n' >&2
        exit 1
    fi
    bin_dir=${bin_dir:-"$HOME/bin"}
elif [ -z "$bin_dir" ]; then
    printf 'The bin directory cannot be empty.\n' >&2
    exit 2
fi

case $bin_dir in
    '~') bin_dir=$HOME ;;
    '~/'*) bin_dir=$HOME/${bin_dir#\~/} ;;
    /*) ;;
    *) bin_dir=$PWD/$bin_dir ;;
esac

if ! mkdir -p "$bin_dir" || [ ! -w "$bin_dir" ]; then
    printf 'Write access to %s is required.\n' "$bin_dir" >&2
    exit 1
fi
bin_dir=$(CDPATH= cd -P -- "$bin_dir" && pwd -P)

source_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
pack_dir=$HOME/.task/tasklocale
locale_link=$pack_dir/locale
wrapper=$bin_dir/tasklocale
if [ -L "$wrapper" ] || { [ -e "$wrapper" ] &&
    { [ ! -f "$wrapper" ] || ! grep -q '^# TaskLocale:' "$wrapper"; }; }; then
    printf 'Command path already exists: %s\n' "$wrapper" >&2
    exit 1
fi

if [ -n "${TASKRC:-}" ]; then
    taskrc=$TASKRC
elif [ -f "$HOME/.taskrc" ] || [ -z "${XDG_CONFIG_HOME:-}" ]; then
    taskrc=$HOME/.taskrc
else
    taskrc=$XDG_CONFIG_HOME/task/taskrc
fi

if [ -e "$locale_link" ] && [ ! -L "$locale_link" ]; then
    printf 'Cannot replace %s because it is not a symlink.\n' "$locale_link" >&2
    exit 1
fi
for alias_name do
    alias_link=$bin_dir/$alias_name
    if [ -L "$alias_link" ]; then
        case $(readlink "$alias_link") in
            tasklocale|"$wrapper"|"$HOME/bin/tasklocale") ;;
            *) printf 'Command path already exists: %s\n' "$alias_link" >&2; exit 1 ;;
        esac
    elif [ -e "$alias_link" ]; then
        printf 'Command path already exists: %s\n' "$alias_link" >&2
        exit 1
    fi
done
mkdir -p "$pack_dir/$lang" "$(dirname -- "$taskrc")"
# A missing wheel or language model must not prevent core localization.
setup_translation() {
    runtime=$pack_dir/translator
    if [ ! -x "$runtime/bin/python" ]; then
        if command -v uv >/dev/null 2>&1; then
            uv venv --python 3.12 "$runtime" || return 1
        else
            python3 -m venv "$runtime" || return 1
        fi
    fi
    if ! "$runtime/bin/python" -c 'import ctranslate2, sentencepiece' 2>/dev/null; then
        if command -v uv >/dev/null 2>&1; then
            uv pip install --python "$runtime/bin/python" 'ctranslate2>=4,<5' 'sentencepiece>=0.2,<0.3' || return 1
        else
            "$runtime/bin/python" -m pip install 'ctranslate2>=4,<5' 'sentencepiece>=0.2,<0.3' || return 1
        fi
    fi
    python3 "$source_dir/install_model.py" "$pack_dir" "$lang" || return 1
    "$runtime/bin/python" "$source_dir/translate.py" "$pack_dir/$lang" <<EOF >/dev/null
["Test."]
EOF
}

if [ "$translation" = yes ] && ! setup_translation; then
    printf '%s\n' 'Warning: machine translation setup failed. Continuing with core localization.' >&2
    translation=no
fi
if [ "$translation" = no ]; then
    touch "$pack_dir/translation-disabled"
elif [ -f "$pack_dir/translation-disabled" ]; then
    rm "$pack_dir/translation-disabled"
fi

cp "$source_dir/translate.py" "$pack_dir/translate.py"
cp "$source_dir/dottaskslashtasklocale/taskrc" "$pack_dir/taskrc"
cp "$source_dir/dottaskslashtasklocale/$lang/taskrc" "$source_dir/dottaskslashtasklocale/$lang/columns" "$pack_dir/$lang/"
cp "$source_dir/dottaskslashtasklocale/$lang/reports" "$source_dir/dottaskslashtasklocale/$lang/glossary" "$pack_dir/$lang/"
if [ -f "$source_dir/dottaskslashtasklocale/$lang/messages" ]; then
    cp "$source_dir/dottaskslashtasklocale/$lang/messages" "$pack_dir/$lang/"
fi
if [ -f "$source_dir/dottaskslashtasklocale/$lang/replies" ]; then
    cp "$source_dir/dottaskslashtasklocale/$lang/replies" "$pack_dir/$lang/"
fi
install -m 755 "$source_dir/tasklocale" "$wrapper"

if [ -L "$locale_link" ] && [ "$(readlink "$locale_link")" != "$lang" ]; then
    rm "$locale_link"
fi
if [ ! -L "$locale_link" ]; then
    ln -s "$lang" "$locale_link"
fi
for alias_name do
    alias_link=$bin_dir/$alias_name
    if [ -L "$alias_link" ] && [ "$(readlink "$alias_link")" != tasklocale ]; then
        rm "$alias_link"
    fi
    if [ ! -L "$alias_link" ]; then
        ln -s tasklocale "$alias_link"
    fi
done

# Earlier versions recorded no manifest. Recognize only known command
# symlinks pointing at our wrapper and never remove a replacement file.
remove_old_links() {
    old_dir=$1
    shift
    for name in tasko tâche tache dafare задача zadacha tarea; do
        link=$old_dir/$name
        [ -L "$link" ] || continue
        case $(readlink "$link") in
            tasklocale|"$old_dir/tasklocale") ;;
            *) continue ;;
        esac
        keep=no
        for active do
            if [ "$name" = "$active" ]; then keep=yes; fi
        done
        if [ "$keep" = no ]; then rm "$link"; fi
    done
}
remove_old_links "$bin_dir" "$@"
if [ -f "$pack_dir/bin-dir" ]; then
    previous=$(cat "$pack_dir/bin-dir")
    if [ "$previous" != "$bin_dir" ] && [ -f "$previous/tasklocale" ] &&
       grep -q '^# TaskLocale:' "$previous/tasklocale"; then
        remove_old_links "$previous"
    fi
fi
printf '%s\n' "$bin_dir" > "$pack_dir/bin-dir"

include='include ~/.task/tasklocale/taskrc'
if [ ! -f "$taskrc" ] || ! grep -Fxq "$include" "$taskrc"; then
    printf '\n%s\n' "$include" >> "$taskrc"
fi

printf 'Installed TaskLocale (%s).\n' "$lang"
for alias_name do
    printf 'Use %s (%s).\n' "$alias_name" "$bin_dir/$alias_name"
done

remaining_path=${PATH:-}:
while [ -n "$remaining_path" ]; do
    entry=${remaining_path%%:*}
    remaining_path=${remaining_path#*:}
    if resolved=$(CDPATH= cd -P -- "${entry:-.}" 2>/dev/null && pwd -P) &&
        [ "$resolved" = "$bin_dir" ]; then
        exit 0
    fi
done
printf 'Warning: %s is not on PATH. Add it or use a full command path above.\n' "$bin_dir" >&2
