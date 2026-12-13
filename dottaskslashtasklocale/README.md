# TaskLocale language packs

Copy or symlink this directory to `~/.task/tasklocale`. The `locale` symlink
selects one of `eo` (Esperanto), `fr` (French), `it` (Italian), `ru` (Russian),
or `es` (Spanish). See the [installation instructions](../README.md#installation).

The shared `taskrc` includes the selected pack's `taskrc`, which defines
command aliases and localized labels for built-in task reports. Each pack's
`columns` file maps localized attribute names and date words to the English
terms that Taskwarrior accepts. The Russian pack includes both Cyrillic and
Latin transliterations in those mappings and aliases.

Report labels follow the default column order. When updating them, check
the corresponding `report.<name>.columns` setting in Taskwarrior. The
[Taskwarrior 2.5.1 translations](https://github.com/GothenburgBitFactory/taskwarrior/blob/v2.5.1/src/i18n.h#L373-L406)
informed the Esperanto, French, Italian, and Spanish headings.
