#!/bin/sh
set -eu

usage() {
    printf 'Usage: %s [--lang CODE | --lang=CODE]\n' "${0##*/}"
    printf 'Languages: eo fr it ru es\n'
}

case $# in
    0)
        printf 'Language (eo fr it ru es): ' >&2
        if ! IFS= read -r lang; then
            printf '\nNo language selected.\n' >&2
            exit 1
        fi
        ;;
    1)
        case $1 in
            --lang=*|—lang=*) lang=${1#*=} ;;
            --help|-h) usage; exit 0 ;;
            *) usage >&2; exit 2 ;;
        esac
        ;;
    2)
        case $1 in
            --lang|—lang) lang=$2 ;;
            *) usage >&2; exit 2 ;;
        esac
        ;;
    *) usage >&2; exit 2 ;;
esac

case $lang in
    eo) alias_name=tasko ;;
    fr) alias_name=tâche ;;
    it) alias_name=dafare ;;
    ru) alias_name=задача ;;
    es) alias_name=tarea ;;
    *) printf 'Unknown language: %s\n' "$lang" >&2; usage >&2; exit 2 ;;
esac

source_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
pack_dir=$HOME/.task/tasklocale
bin_dir=$HOME/bin
alias_dir=/usr/local/bin
locale_link=$pack_dir/locale
alias_link=$alias_dir/$alias_name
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
if [ -e "$alias_link" ] || [ -L "$alias_link" ]; then
    if [ ! -L "$alias_link" ] || [ "$(readlink "$alias_link")" != "$wrapper" ]; then
        printf 'Command path already exists: %s\n' "$alias_link" >&2
        exit 1
    fi
elif ! mkdir -p "$alias_dir" || [ ! -w "$alias_dir" ]; then
    printf 'Write access to %s is required to create %s.\n' "$alias_dir" "$alias_link" >&2
    exit 1
fi

mkdir -p "$pack_dir/$lang" "$bin_dir" "$(dirname -- "$taskrc")"
cp "$source_dir/dottaskslashtasklocale/taskrc" "$pack_dir/taskrc"
cp "$source_dir/dottaskslashtasklocale/$lang/taskrc" "$source_dir/dottaskslashtasklocale/$lang/columns" "$pack_dir/$lang/"
install -m 755 "$source_dir/tasklocale" "$wrapper"

if [ -L "$locale_link" ] && [ "$(readlink "$locale_link")" != "$lang" ]; then
    rm "$locale_link"
fi
if [ ! -L "$locale_link" ]; then
    ln -s "$lang" "$locale_link"
fi
if [ ! -L "$alias_link" ]; then
    ln -s "$wrapper" "$alias_link"
fi

include='include ~/.task/tasklocale/taskrc'
if [ ! -f "$taskrc" ] || ! grep -Fxq "$include" "$taskrc"; then
    printf '\n%s\n' "$include" >> "$taskrc"
fi

printf 'Installed TaskLocale (%s). Use %s (%s).\n' "$lang" "$alias_name" "$alias_link"
