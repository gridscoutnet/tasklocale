# TaskLocale

TaskLocale is a Python 3 wrapper for Taskwarrior. Its language packs add
localized commands, attribute names, date words, and completion vocabulary.
They also set localized column headings for 17 built-in task reports, including
`next`, `list`, and `minimal`.

**Compatibility.** TaskLocale is intended to work with Taskwarrior 2 and 3
and has been tested with versions up to 3.6.0.

## Machine translation

TaskLocale uses CTranslate2 and SentencePiece locally. No task data goes
to a translation service. The wrapper batches adjacent complete lines from
each terminal read. A two-second deadline covers translation for the whole
invocation. If inference fails, uncached messages remain in English.

Terminal stderr is eligible for translation even for reports. Common task
actions, help and news also translate stdout. Ordinary reports, completion
and redirected streams bypass stdout translation.

Summary, history (including graphical history) and burndown reports use
pack labels for terminal output. Project names, chart data, counts and dates
stay local and bypass the model. Month labels use short localized names.
Each pack supplies corrections for common messages. These match whole
lines with variable numbers or protected values, before the cache or model
is consulted. Unfamiliar messages use CTranslate2 (beam size eight for
Esperanto). The pack glossary then corrects selected terms and phrases
when the original English contains a matching cue. It also applies to
cached model output before quoted values are restored. These rules do
not retrain the model and can miss or misinterpret unfamiliar contexts.

The information report gets separate handling. Try `tasklocale 1 info`,
`tasklocale 1 information`, a localized alias or just `tasklocale 1`.
TaskLocale uses the language pack for familiar field names and urgency
factors. It translates unfamiliar labels and complete modification messages
locally. Values, annotations, timestamps and urgency calculations stay intact.
Wrapped or unrecognized entries may remain in English. The installer adds
an explicit `info` alias because command abbreviations are disabled.

Numbers go into the model verbatim. In every language, TaskLocale accepts
a decimal point in place of a comma or vice versa and restores the original
spelling before display. For example, if the model renders `0.50` as `0,50`,
the translated line still shows `0.50`. A result of `0,5` loses a trailing
zero, so TaskLocale prints the original English line instead.

The same checks apply to fresh translations and cache hits. Numbers can
move within a line, but every digit, sign, exponent and repetition must
survive. Numbers containing multiple separators must match exactly.
Quoted descriptions
and UUIDs are masked separately with unused numbers from 999 down to 11.
The check cannot detect mistranslations that leave the numbers intact.

Translated messages may contain personal information. They are cached
locally under `~/.task/tasklocale/translations/ct2-v3/` by language.
Remove that directory to clear the cache.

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

Install Python 3, curl and Taskwarrior and make sure `task` is on your `PATH`.
Installation uses uv with Python 3.12 if available, otherwise Python's
`venv` and pip. Use a Python version with CTranslate2 and SentencePiece wheels.
Internet access is needed for initial installation. The installer creates a
private environment under `~/.task/tasklocale/translator` and downloads the
selected [English translation model](https://github.com/argosopentech/argospm-index)
(65–196 MB). It verifies the archive's SHA-256 checksum before extraction.
Installed models are retained when switching languages.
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

## Testing

Run `python3 -m unittest` for the offline tests. To include real inference,
install all five packs successively and run
`TASKLOCALE_TEST_PACKS="$HOME/.task/tasklocale" python3 -m unittest`.
Model tests use synthetic messages and temporary caches.
