# TaskLocale

TaskLocale lets you use Taskwarrior in your language. Type localized
command names, report names, field names, and predefined values such as
statuses, dates, and days of the week. See localized column headings in 17 built-in
reports, including `next`, `list`, and `minimal`.

In Spanish, add a task due tomorrow and check what to do next.

```text
$ tarea agrega proyecto:casa +compras vence:mañana -- Comprar pan
El proyecto 'casa' ha cambiado. El proyecto 'casa' está completado al 0 %. Queda 1 tarea.
Se creó la tarea 1.

$ tarea próximas
ID Edad Proyecto Etiqueta Vencimiento Descripción Urg
-- ---- -------- -------- ----------- ----------- ----
 1    - casa     compras         8h   Comprar pan 10.4

1 tarea
```

See [more terminal sessions](#terminal-sessions) for examples in all five languages.

Here, `agrega` means `add`, `próximas` selects the `next` report, and
`vence:mañana` means `due:tomorrow`.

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

For translation and language-pack conventions, see the
[language-pack guide](dottaskslashtasklocale/README.md).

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

## What remains unlocalized

* **Virtual tags** keep their Taskwarrior names, such as `PENDING`,
  `OVERDUE`, and `TODAY`, so you can use them directly in filters.
* **Your data** keeps its original spelling, including descriptions,
  annotations, project names, and tags.
* **Machine-readable output** such as JSON exports keeps Taskwarrior’s
  field names and values so scripts can read it unchanged.

You can type filters in your language. For example, TaskLocale accepts
`estado:pendiente` in Spanish. When Taskwarrior displays that filter,
TaskLocale preserves the native form `status:pending` so you can copy
it into a `task` command.

## Terminal sessions

### Spanish

Change the due date of the task from the opening example and inspect
the modification log. Only the log portion of the information report is shown.

```text
$ tarea 1 modifica vence:hoy
Modificando la tarea 1 'Comprar pan'.
Se modificó 1 tarea.
El proyecto 'casa' está completado al 0 %. Queda 1 tarea.

$ tarea 1 información

Fecha                Modificación
------------------- ----------------------------------------------------------------
2026-12-16 15:18:21 Se estableció la descripción 'Comprar pan'.
                    Se fijó el vencimiento para el '2026-12-17 00:00:00'.
                    Se registró la tarea el '2026-12-16 15:18:21'.
                    Se estableció el proyecto 'casa'.
                    Se añadió la etiqueta 'compras'.
                    Se estableció el estado 'pendiente'.
                    El vencimiento cambió del '2026-12-17 00:00:00' al '2026-12-16 00:00:00'.
```

Check project counts and monthly activity, then complete the task.

```text
$ tarea proyectos
Proy.   Tareas
------- ------
casa         1

1 proyecto (1 tarea)

$ tarea historial
Año  Mes      Altas    Hechas   Bajas Neto
2026 dic          1         0       0    1

     Media        1         0       0    1

$ tarea 1 termina
Se completó la tarea 1 'Comprar pan'.
Se completó 1 tarea.
El proyecto 'casa' ha cambiado. El proyecto 'casa' está completado al 100 %. Quedan 0 tareas de un total de 1.
```

### Esperanto

```text
$ tasko kreu limo:morgaŭ -- Aĉeti panon
Tasko 1 kreita.

$ tasko listo
ID Aĝo  Datlimo    Priskribo       Urĝ
-- ---- ---------- --------------- ----
 1 1s   2026-12-17 Aĉeti panon     8.63

1 tasko
```

### French

```text
$ tâche ajoute échéance:demain -- Acheter du pain
Tâche 1 créée.

$ tâche minimale
ID Description
-- -------------------
 1 Acheter du pain

1 tâche
```

### Italian

```text
$ dafare aggiungi scadenza:domani -- Comprare il pane
Attività 1 creata.

$ dafare elenco
ID Età Scadenza   Descrizione          Urg
-- --- ---------- -------------------- ----
 1   - 2026-12-17 Comprare il pane     8.63

1 attività
```

### Russian

```text
$ задача добавь срок:завтра -- Купить хлеб
Создана задача 1.

$ задача список
ИД Возраст Срок       Описание        Срочн
-- ------- ---------- --------------- -----
 1       - 2026-12-17 Купить хлеб      8.63

1 задача
```

## Other messages

TaskLocale uses offline machine translation at runtime for some Taskwarrior
messages. It allows up to two seconds of machine translation time per
Taskwarrior command. Messages that fail to translate or exceed that shared
budget stay in English. In live-model tests across all five languages,
translation averaged under 200 milliseconds per Taskwarrior command.
Command examples are preserved.

TaskLocale uses fixed choices for standard terminal confirmations, even
when machine translation is disabled or unavailable. Reply with a displayed
word, an alternate spelling, or any nonempty prefix of either, ignoring case
and accents. Russian spellings use either Cyrillic or Latin transliteration.
If a prefix matches multiple displayed choices, enter more characters until
every match identifies the same choice.

| Language | Yes | No | All | Quit |
|---|---|---|---|---|
| Esperanto | jes | ne | ĉiuj, cxiuj, ciuj | haltu |
| French | oui | non | tout | quitter |
| Italian | sì, si | no | tutto | esci |
| Russian | да, da | нет, net | все, vse | прервать, prervat |
| Spanish | sí, si | no | todo | interrumpir |

Other prompts, including editor sessions, use Taskwarrior’s own interaction.
Time spent waiting for a reply does not count toward the translation budget.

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
