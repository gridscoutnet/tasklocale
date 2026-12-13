# TaskLocale

TaskLocale is a Python 3 wrapper for Taskwarrior 3. Its language packs add
localized commands, attribute names, date words, and completion vocabulary.
They also set localized column headings for 17 built-in task reports, including
`next`, `list`, and `minimal`.

**Out of scope.** Translating Taskwarrior's own help, errors, warnings,
prompts, and status messages is outside TaskLocale's scope. Taskwarrior
continues to display those messages in English.

I include only languages that I’ve personally studied and can speak to some extent.

| Language | Pack | Example |
| --- | --- | --- |
| Esperanto | `eo` | `tasklocale kreu limo:morgaŭ -- Aĉeti panon` |
| French | `fr` | `tasklocale ajoute échéance:demain -- Acheter du pain` |
| Italian | `it` | `tasklocale aggiungi scadenza:domani -- Comprare il pane` |
| Russian | `ru` | `tasklocale добавь срок:завтра -- Купить хлеб` |
| Spanish | `es` | `tasklocale agrega vence:mañana -- Comprar pan` |

French, Italian, and Spanish accented command aliases also accept spellings
without diacritics. The Russian pack accepts Cyrillic and Latin transliteration
for commands, attributes, and date words, even within one command. Its report
headings are in Cyrillic.

The current packs were tested with Taskwarrior 3.6.0. The
[earlier Esperanto-only wrapper](https://github.com/jeremyreeder/tasklocale/tree/3b7461004380a2b249765630388d48db19ce92b7)
was written for Taskwarrior 2 and requires Python 2.

## Installation

Install Python 3 and Taskwarrior 3, and make sure `task` and `~/bin` are on
your `PATH`. From the repository directory, run:

```sh
mkdir -p ~/.task ~/bin
cp -R dottaskslashtasklocale ~/.task/tasklocale
cp tasklocale ~/bin/
ln -s eo ~/.task/tasklocale/locale
```

These commands assume a fresh installation and select Esperanto. Substitute
any pack code from the table for `eo` to select another language. To upgrade
an existing installation, update the wrapper, the shared `taskrc`, and the
pack you use. If your Esperanto symlink still points to `epo-RUS`, update it
to point to `eo`.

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

Use the command and attribute spellings from your selected language pack. For
example, the Spanish command below filters the next-task report by project.

```sh
tasklocale proyecto:casa próximas
```

The Russian example above can also be written as
`tasklocale dobav srok:zavtra -- Купить хлеб`. The Latin spellings use `kh`
for `х`, `shch` for `щ`, and omit the soft and hard signs.

Use `--` to pass description text verbatim. Use ISO 8601 durations such as
`P2W` for two weeks. Run `tasklocale _commands` to list command aliases and
`tasklocale _columns` to list the available attribute and date vocabulary.
