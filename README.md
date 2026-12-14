# TaskLocale

TaskLocale is a Python 3 wrapper for Taskwarrior. Its language packs add
localized commands, attribute names, date words, and completion vocabulary.
They also set localized column headings for 17 built-in task reports, including
`next`, `list`, and `minimal`.

**Compatibility.** TaskLocale is intended to work with Taskwarrior 2 and 3
and has been tested with versions up to 3.6.0.

**Out of scope.** Translating Taskwarrior's own help, errors, warnings,
prompts, and status messages is outside TaskLocale's scope. Taskwarrior
continues to display those messages in English.

Taskwarrior removed its built-in translations because they were costly to
maintain and had become outdated. The maintainers planned a gettext
replacement, contingent on a volunteer implementing it.
[Maintainer explanation](https://github.com/GothenburgBitFactory/taskwarrior/issues/1520#issuecomment-751909337) ·
[Gettext plan](https://github.com/GothenburgBitFactory/taskwarrior/issues/1991#issuecomment-374005223)

I include only languages that I’ve actively studied for at least a year.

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

## Installation

Install Python 3 and Taskwarrior, and make sure `task` is on your `PATH`.
From the repository directory, run:

```sh
./install.sh
```

Use `--lang=CODE` and `--bin-dir=DIR` to skip the corresponding prompts.
The default bin directory is `~/bin`.

The installer puts the wrapper and localized command symlink in the same
directory, sets up the language pack, and prints the command to use. Run it
again to upgrade or select another pack. TaskLocale uses one active pack
at a time.

If you customize a built-in report’s columns, set its matching
`report.<name>.labels` after the TaskLocale include in your Taskwarrior
configuration so the headings match your layout.

## Usage

Use the command and attribute spellings from your selected language pack. For
example, the Spanish command below filters the next-task report by project.

```sh
tasklocale proyecto:casa próximas
```

The French installer creates both `tâche` and `tache`.

The Russian pack installs both `задача` and `zadacha`. The example above can
also be written as `zadacha dobav srok:zavtra -- Купить хлеб`. The Latin spellings use `kh`
for `х`, `shch` for `щ`, and omit the soft and hard signs.

Use `--` to pass description text verbatim. Use ISO 8601 durations such as
`P2W` for two weeks. Run `tasklocale _commands` to list command aliases and
`tasklocale _columns` to list the available attribute and date vocabulary.
