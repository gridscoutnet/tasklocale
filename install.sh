#!/bin/sh
set -eu

usage() {
    printf 'Usage: %s [--lang CODE] [--bin-dir DIR]\n' "${0##*/}"
    printf 'Languages: eo fr it ru es\n'
    printf 'Bin directory: any writable directory (default: ~/bin)\n'
}

unset lang bin_dir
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
    eo) alias_name=tasko ;;
    fr) alias_name=tâche ;;
    it) alias_name=dafare ;;
    ru) alias_name=задача ;;
    es) alias_name=tarea ;;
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
alias_link=$bin_dir/$alias_name
wrapper=$bin_dir/tasklocale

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
alias_target=
if [ -L "$alias_link" ]; then
    alias_target=$(readlink "$alias_link")
    case $alias_target in
        tasklocale|"$wrapper"|"$HOME/bin/tasklocale") ;;
        *) printf 'Command path already exists: %s\n' "$alias_link" >&2; exit 1 ;;
    esac
elif [ -e "$alias_link" ]; then
    printf 'Command path already exists: %s\n' "$alias_link" >&2
    exit 1
fi
mkdir -p "$pack_dir/$lang" "$(dirname -- "$taskrc")"
cp "$source_dir/dottaskslashtasklocale/taskrc" "$pack_dir/taskrc"
cp "$source_dir/dottaskslashtasklocale/$lang/taskrc" "$source_dir/dottaskslashtasklocale/$lang/columns" "$pack_dir/$lang/"
install -m 755 "$source_dir/tasklocale" "$wrapper"

if [ -L "$locale_link" ] && [ "$(readlink "$locale_link")" != "$lang" ]; then
    rm "$locale_link"
fi
if [ ! -L "$locale_link" ]; then
    ln -s "$lang" "$locale_link"
fi
if [ "$alias_target" != tasklocale ]; then
    if [ -n "$alias_target" ]; then
        rm "$alias_link"
    fi
    ln -s tasklocale "$alias_link"
fi

include='include ~/.task/tasklocale/taskrc'
if [ ! -f "$taskrc" ] || ! grep -Fxq "$include" "$taskrc"; then
    printf '\n%s\n' "$include" >> "$taskrc"
fi

printf 'Installed TaskLocale (%s). Use %s (%s).\n' "$lang" "$alias_name" "$alias_link"

remaining_path=${PATH:-}:
while [ -n "$remaining_path" ]; do
    entry=${remaining_path%%:*}
    remaining_path=${remaining_path#*:}
    if resolved=$(CDPATH= cd -P -- "${entry:-.}" 2>/dev/null && pwd -P) &&
        [ "$resolved" = "$bin_dir" ]; then
        exit 0
    fi
done
printf 'Warning: %s is not on PATH. Add it or use %s directly.\n' "$bin_dir" "$alias_link" >&2
