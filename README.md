# TaskLocale

TaskLocale lets you use Taskwarrior in your language. Type localized
command names, report names, field names, and predefined values such as
statuses, dates, and days of the week. See localized column headings in 17 built-in
reports, including `next`, `list`, and `minimal`.

For example, in Spanish, add a task due tomorrow and show the next tasks
in the `casa` project.

```sh
tarea agrega proyecto:casa vence:mañana -- Comprar pan
tarea proyecto:casa próximas
```

```text
ID Edad Proyecto Vencimiento Descripción Urg
-- ---- -------- ----------- ----------- ----
 1    - casa            9h   Comprar pan 9.62
```

Here, `agrega` means `add`, `próximas` selects the `next` report, and
`vence:mañana` means `due:tomorrow`. Project names, tags (including virtual
tags), and task descriptions keep their original spelling.

## Languages

| Language | Pack | Example |
| --- | --- | --- |
| Esperanto | `eo` | `tasko kreu limo:morgaŭ -- Aĉeti panon` |
| French | `fr` | `tâche ajoute échéance:demain -- Acheter du pain` |
| Italian | `it` | `dafare aggiungi scadenza:domani -- Comprare il pane` |
| Russian | `ru` | `задача добавь срок:завтра -- Купить хлеб` |
| Spanish | `es` | `tarea agrega vence:mañana -- Comprar pan` |

French, Italian, and Spanish accented command aliases also accept spellings
without diacritics. The Russian pack accepts Cyrillic and Latin transliteration
for commands, attributes, and date words, and its report headings are in Cyrillic.

I include only languages that I’ve actively studied for at least a year.

## Installation

TaskLocale is a Python 3 wrapper for Taskwarrior 2 and 3, tested through
version 3.6.0. Install Python 3 and Taskwarrior. Make sure `task` is
on your `PATH`, then run the installer from the repository directory.

```sh
./install.sh
```

Choose a language and a bin directory (default `~/bin`). To skip the
prompts, supply both options, for example
`./install.sh --lang=es --bin-dir="$HOME/bin"`.

The installer prints the command to use. Run it again to upgrade or switch
languages. Switching removes obsolete TaskLocale command links.
One pack is active at a time.

Add `--no-translation` for an offline installation with localized input
and report headings. By default the installer also downloads an optional
language model (65–196 MB) using curl and installs its dependencies.
If that fails, core localization still works.

## Using your language pack

Use the localized command or `tasklocale` interchangeably. For example,
`tasklocale proyecto:casa próximas` runs the Spanish report shown above.

For pending tasks due before tomorrow, combine a status with a field modifier.

```sh
tarea estado:pendiente vence.antes:mañana lista
```

* Run `tarea --vocabulary` (or `tasklocale --vocabulary`) to see the active
  pack’s terms alongside their English equivalents.
* Run `tasklocale _commands` to list command and report aliases.
* Run `tasklocale _columns` to list field names and predefined values.
* Use `--` before a description to pass it verbatim. Use ISO 8601 durations
  such as `P2W` for two weeks.

The French pack installs both `tâche` and `tache`. The Russian pack installs
`задача` and `zadacha`. For example, you can also write the Russian command
above as `zadacha dobav srok:zavtra -- Купить хлеб`. The Latin spellings use
`kh` for `х`, `shch` for `щ`, and omit the soft and hard signs.

If you customize a report’s columns, set `report.<name>.labels` after the
TaskLocale include in your Taskwarrior configuration so the headings match
your layout.

## Other messages

TaskLocale translates some Taskwarrior messages offline. If translation
fails or takes more than two seconds, the original English remains.
Filters and command examples are preserved. Cached messages may contain
personal information. Clear them by removing `~/.task/tasklocale/translations/`.

## Testing

Run `python3 -m unittest`. To include live model tests, install all five
packs successively and run
`TASKLOCALE_TEST_PACKS="$HOME/.task/tasklocale" python3 -m unittest`.

## Background

Taskwarrior removed its built-in translations because they were costly to
maintain and had become outdated. The maintainers planned a gettext
replacement, contingent on a volunteer implementing it.
[Maintainer explanation](https://github.com/GothenburgBitFactory/taskwarrior/issues/1520#issuecomment-751909337) ·
[Gettext plan](https://github.com/GothenburgBitFactory/taskwarrior/issues/1991#issuecomment-374005223)
