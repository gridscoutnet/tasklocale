# Language packs

The `locale` symlink selects the active pack. See the
[main README](../README.md) for installation and usage.

* `taskrc` defines command and report aliases and sets column headings
  with `report.<name>.labels`. Keep labels in the same order as the columns.
* `columns` maps localized field names and predefined values to Taskwarrior
  terms. Give each accepted spelling its own row. Prefix status values with
  `status:` on both sides and modifiers with a dot, as in `.antes` and
  `.before`. The wrapper supplies the localized status field in the vocabulary.
* `reports` maps English headings, labels, and reference descriptions to
  localized text. Preserve project names, tags, filters, and command syntax.
* Optional `replies` defines fixed confirmation choices. Put the English
  choice first, followed by the localized spelling and any alternate spellings.
  Each spelling and its unique initial can be used as a reply.

Data files other than `taskrc` are tab-separated. For recurring translation
errors, use `messages` for whole lines (preserve each `{}` in order) or
`glossary` for phrases (English cue word, translated regex, replacement).
