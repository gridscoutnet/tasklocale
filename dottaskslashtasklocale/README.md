# Language packs

The `locale` symlink selects the active pack. See the
[main README](../README.md) for installation and usage.

## Translation conventions

* Use the language's natural spelling, capitalization and punctuation in
  displayed text. Use consistent terms for tasks, projects, tags, annotations,
  statuses and dates across commands, headings, help and messages.
* Use lowercase, shell-friendly input terms. Prefer imperative verbs for
  actions (as in `agrega` and `borra`) and nouns or adjectives for reports
  and fields (as in `proyectos` and `pendiente`). Adjectives describing groups
  of tasks normally agree in gender and number with the local word for tasks.
* Give alternate input spellings explicitly. Ordinary commands and filter
  terms use aliases and dictionary entries. Confirmation replies also have
  Unicode case and accent normalization.
  * French, Italian and Spanish use the accented spelling first and provide
    an accent-free alternative where needed, such as `échéance` / `echeance`
    and `mañana` / `manana`. Prefer shell-friendly apostrophe-free terms
    where appropriate, such as French `aujourdhui`.
  * Esperanto uses its customary letters and x-system alternatives, such as
    `morgaŭ` / `morgaux` and `viŝu` / `visxu`.
  * Russian uses Cyrillic for display and supports both Cyrillic and Latin
    input. Follow the existing transliteration, such as `задача` / `zadacha`
    and `добавь` / `dobav`, using `kh` for `х`, `shch` for `щ`, and
    omitting the soft and hard signs.
* Preserve user data, numeric values, IDs, UUIDs, Taskwarrior configuration
  keys, operators, filter syntax, virtual tag identifiers and command
  examples. Translate the surrounding display text, including local decimal
  separators where appropriate.

## Pack files

Each pack is a directory named for its language code. Use UTF-8. Except for
`taskrc`, files contain one record per line with literal tab separators
between fields. Keep headers and comments in this guide or in `taskrc`.

| File | Record format |
|---|---|
| `taskrc` | Taskwarrior configuration, including `alias.local=english` |
| `columns` | Localized input term → English Taskwarrior term |
| `reports` | Exact English label or description → localized text |
| `messages` | Exact English message template → localized template |
| `glossary` | English cue word → localized regex → replacement |
| `replies` | English action → localized choice → optional alternate spellings |

### Commands, fields and dates

In `taskrc`, use a separate `alias.` entry for each alternate spelling.
Keep the right-hand side in Taskwarrior's native syntax. Use dots for report
variants where appropriate. The shared configuration disables automatic
command abbreviations, so define useful short forms explicitly. Translate
`nag` and keep each `report.<name>.labels` list in the same order and with
the same number of comma-separated headings as the corresponding report's
columns. Prefer compact headings that fit a terminal.

In `columns`, put the preferred localized spelling before its alternatives
because the wrapper also uses these terms for some information labels.
Include field names, date vocabulary, weekdays and months with conventional
abbreviations, status values and modifiers. Give every accepted input spelling
its own row. Prefix status values with `status:` on both sides, regardless
of the localized name of the status field. Prefix modifiers with a dot,
as in `.antes` → `.before`. The wrapper supplies the localized status field
in the vocabulary.

### Output and model corrections

`reports` contains stable headings, singular and plural count nouns,
legends, calendar labels and help descriptions. Keep English keys exact,
including capitalization. Preserve the order of grouped weekday and month
labels and leave native command examples and technical identifiers intact.

`messages` provides optional deterministic translations for common whole
messages. Preserve the same number and order of `{}` placeholders, which
represent numbers or protected values. Translate singular and plural
templates separately. For example, Spanish distinguishes
`Completed {} task.` and `Completed {} tasks.`.

`glossary` corrects recurring local-model translation errors. The lowercase
English cue word must occur in the source message. The second field is a
case-insensitive regex matching the translated text, with word boundaries
added by the wrapper. The third field is its replacement and can reuse
captures such as `\1`. Keep rules specific to the relevant Taskwarrior term.
Use an empty glossary if no corrections are needed.

### Confirmation choices

Provide exactly one row for each of `yes`, `no`, `all` and `quit`.
The first field identifies the English action passed to Taskwarrior. The
remaining fields contain the displayed localized choice and its alternate
spellings, including other alphabets or transliterations where applicable.

A reply can be any nonempty, case-insensitive, accent-insensitive prefix of
a displayed spelling, as long as every matching spelling identifies the
same offered action. Prefer choices with distinct initials. When two
choices share an initial, ensure a longer prefix can distinguish them.
English words and initials are valid only where they match a localized
spelling under the same rules.

Prefer single-word choices and alternate spellings. Prompts use compact
slash separators, with spaces around the slashes when an offered spelling
contains multiple words.

## Adding a language

Use an existing pack as a template, following the language inclusion
convention in the main README. Register the language code and localized
command links (including the old-link cleanup list) in `install.sh`, the
supported language list and `INFO_LABELS` in `tasklocale`, and the pinned
local-model version and checksum in `install_model.py`. Add any
language-specific plural or grammatical handling that the data files cannot
express.

Extend the language examples, confirmation tests and live-model tests in
`test_localization.py`, `test_tasklocale.py` and `test_models.py`. Run
`python3 -m unittest` from the repository root. Exercise task creation,
filters, reports, both types of confirmation, alternate spellings and
untranslated user data with the model enabled and disabled. Follow the
main README's instructions for running the live-model tests.
