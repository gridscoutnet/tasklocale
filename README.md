# TaskLocale

TaskLocale is a Python 3 wrapper for Taskwarrior. The included Esperanto (`eo`), French (`fr`),
Italian (`it`), Russian (`ru`), and Spanish (`es`) packs add command aliases and translate attribute names
and date words on the command line. The packs also translate column headings
in the built-in task reports. Taskwarrior still supplies most other output in
English.

## Installation

Install Python 3 and Taskwarrior 3, and make sure `task` and `~/bin` are on
your `PATH`. From the repository directory, run:

```sh
mkdir -p ~/.task ~/bin
cp -R dottaskslashtasklocale ~/.task/tasklocale
cp tasklocale ~/bin/
ln -s eo ~/.task/tasklocale/locale
```

These commands assume a fresh TaskLocale installation. For an existing
installation, copy the repository's `eo` pack into your installed
`tasklocale` directory, replace the `locale` symlink so that it points to
`eo`, and update the wrapper and shared `taskrc` from the repository.

Set the `locale` symlink target to the language pack you want to use. To
switch an existing installation, copy that pack into your installed
`tasklocale` directory and update the symlink.

Add the following line to your Taskwarrior configuration file:

```text
include ~/.task/tasklocale/taskrc
```

If you customize a built-in report’s columns, set its matching
`report.<name>.labels` after this include so the headings match your layout.

To use the Esperanto name `tasko`, optionally run
`ln -s tasklocale ~/bin/tasko`. For Spanish, you can use
`ln -s tasklocale ~/bin/tarea`.

## Usage

```sh
tasklocale kreu limo:morgaŭ -- Aĉeti panon
tasklocale projekto:hejmo proksimaj
tasklocale _commands
tasklocale _columns
```

With the Spanish pack:

```sh
tasklocale agrega vence:mañana -- Comprar pan
tasklocale proyecto:casa próximas
```

With the Italian pack, run `tasklocale aggiungi scadenza:domani -- Comprare il pane`.

With the French pack, run `tasklocale ajoute échéance:demain -- Acheter du pain`.

The Russian pack accepts both Cyrillic and Latin transliteration in the same
installation. For example, these commands are equivalent:

```sh
tasklocale добавь срок:завтра -- Купить хлеб
tasklocale dobav srok:zavtra -- Купить хлеб
```

The Latin spellings use `kh` for `х`, `shch` for `щ`, and omit the soft and
hard signs. Use `_commands` and `_columns` to look up the accepted spellings.

Use `--` to pass description text verbatim. Use ISO 8601 durations such as
`P2W` for two weeks. The `_commands` and `_columns` helpers list command
aliases and the available attribute and date vocabulary.
