# Language packs

`locale` selects a pack. Each pack’s `taskrc` defines aliases and report labels, and `columns` maps localized input to Taskwarrior terms.

See the [main README](../README.md) for installation and usage.

The tab-separated `reports` file maps English report labels to compact
localized labels. The optional `messages` file supplies translations for
specific recurring messages. Each `{}` matches a number or a protected
text token. Preserve all slots in order. Other messages use the local model.
Keep only corrections needed by the specific pack. Before removing a pattern,
check uncached model output with the glossary enabled, varying the counts,
IDs and protected values. A good result for one ID may not generalize.

Each `glossary` row has three tab-separated fields. The first is a
lowercase English cue word, the second a case-insensitive Python regular
expression for the translated phrase, and the third its replacement.
Rules run in order at word boundaries. Use capture groups to retain
inflections and numbers. The cue `matches` has extra checks for a search
result count. Test new rules against both intended and unrelated senses.

A decimal point/comma substitution alone does not require a message
correction. TaskLocale restores the source separator before applying
the glossary and checks the result again before display. Test changes
with signs, repeated values and trailing zeros such as `-0.50`.
