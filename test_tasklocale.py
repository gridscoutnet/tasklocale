import re
import runpy
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import ANY, Mock, call, patch


class TranslationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.api = Mock(side_effect=lambda query, lang, timeout: query.replace("task", "tâche").split("\n"))
        self.module = runpy.run_path("tasklocale")
        self.module["main"].__globals__.update(CONFIG=self.root, request_translation=self.api)
        self.translate = self.module["Translator"]("fr").translate

    def test_batch_deduplicates_without_persisting(self):
        uuid = "79ea7921-9aab-45fe-ae61-a788ecb81587"
        lines = [f"Completed task 1 'secret {uuid}'.", "Completed 1 task.", "Completed 1 task.", uuid, "\u001b[0m"]
        self.assertEqual(self.translate(lines), [s.replace("task", "tâche") for s in lines])
        self.api.assert_called_once_with("Completed task 1 999.\nCompleted 1 task.", "fr", ANY)
        self.assertEqual(self.module["Translator"]("fr").translate(["Completed 1 task."]), ["Completed 1 tâche."])
        self.assertEqual(self.api.call_count, 2)
        self.assertFalse((self.root / "translations").exists())

    def test_prompt_translation_preserves_private_text(self):
        (self.root / "fr").symlink_to(Path("dottaskslashtasklocale/fr").resolve())
        self.api.side_effect = None
        self.api.return_value = ["Modifier la tâche 1 999 ?"]
        translator = self.module["Translator"]("fr")
        display, replies = self.module["localized_prompt"](
            "Modify task 1 'private task'? (yes/no/all/quit) ", translator)
        self.assertIn("'private task'", display)
        self.assertTrue(display.endswith("(oui/non/tout/quitter) "))
        self.assertEqual(replies["q"], "quit")
        self.assertEqual(replies["quit"], "quit")
        self.assertEqual(replies["no"], "no")
        self.assertNotIn("yes", replies)
        self.assertNotIn("private task", self.api.call_args.args[0])
        self.assertIsNone(self.module["localized_prompt"]("Press Enter to continue", translator))

    def test_prompt_replies_in_all_languages(self):
        import subprocess
        import unicodedata

        expected = {
            "eo": {
                "yes": ("jes",), "no": ("ne",),
                "all": ("ĉiuj", "cxiuj", "ciuj"),
                "quit": ("haltu",),
            },
            "es": {
                "yes": ("sí", "si"), "no": ("no",),
                "all": ("todo",), "quit": ("interrumpir",),
            },
            "fr": {
                "yes": ("oui",), "no": ("non",),
                "all": ("tout",), "quit": ("quitter",),
            },
            "it": {
                "yes": ("sì", "si"), "no": ("no",),
                "all": ("tutto",), "quit": ("esci",),
            },
            "ru": {
                "yes": ("да", "da"),
                "no": ("нет", "net"),
                "all": ("все", "vse"),
                "quit": ("прервать", "prervat"),
            },
        }
        displays = {
            "eo": ("jes", "ne", "ĉiuj [cxiuj, ciuj]", "haltu"),
            "es": ("sí [si]", "no", "todo", "interrumpir"),
            "fr": ("oui", "non", "tout", "quitter"),
            "it": ("sì [si]", "no", "tutto", "esci"),
            "ru": ("да [da]", "нет [net]", "все [vse]", "прервать [prervat]"),
        }
        for lang in expected:
            (self.root / lang).symlink_to(Path("dottaskslashtasklocale", lang).resolve())
        prompt = self.module["localized_prompt"]
        reply_key = self.module["reply_key"]
        for mode in ("enabled", "timeout", "disabled"):
            if mode == "disabled":
                (self.root / "translation-disabled").touch()
            for lang, choices_and_aliases in expected.items():
                with self.subTest(mode=mode, lang=lang):
                    self.api.reset_mock()
                    self.api.side_effect = (subprocess.TimeoutExpired("translator", 2)
                                            if mode == "timeout" else None)
                    self.api.return_value = ["Translated question?"]
                    translator = self.module["Translator"](lang)
                    for choices in ("yes/no", "y/n", "yes/no/all/quit"):
                        display, replies = prompt(f"Modify task? ({choices}) ", translator)
                        available = list(choices_and_aliases) if choices.endswith("quit") else ["yes", "no"]
                        self.assertTrue(display.endswith(
                            f"({'/'.join(displays[lang][:len(available)])}) "))
                        self.assertTrue(display.startswith("Translated question?" if mode == "enabled"
                                                           else "Modify task?"))
                        prefixes = {}
                        for choice in available:
                            for spelling in choices_and_aliases[choice]:
                                for length in range(1, len(spelling) + 1):
                                    prefix = spelling[:length]
                                    key = reply_key(prefix)
                                    self.assertEqual(prefixes.setdefault(key, choice), choice)
                                    uppercase = unicodedata.normalize("NFD", prefix.upper())
                                    self.assertEqual(replies[reply_key(f" {uppercase} ")], choice)
                                    accented = uppercase[0] + "\u0301" + uppercase[1:]
                                    self.assertEqual(replies[reply_key(accented)], choice)
                                self.assertNotIn(reply_key(spelling + "x"), replies)
                        self.assertEqual(replies, prefixes)
                        for invalid in ("", "y", "yes", "yesplease", "a", "all", "дa", "nет",
                                        "confirm", "1", "2", "3", "4"):
                            self.assertNotIn(reply_key(invalid), replies)
                        if lang != "fr" or len(available) != 4:
                            self.assertNotIn("q", replies)
                            self.assertNotIn("quit", replies)
                        if lang in ("eo", "ru"):
                            self.assertNotIn("no", replies)
                    self.assertIsNone(prompt("Press Enter to continue", translator))
                    if mode == "disabled":
                        self.api.assert_not_called()
                    elif mode == "timeout":
                        self.api.assert_called_once_with("Modify task?", lang, ANY)
                    else:
                        self.assertEqual(self.api.call_args_list, [call("Modify task?", lang, ANY)] * 3)

    def test_ambiguous_prompt_prefixes(self):
        (self.root / "ru").mkdir()
        path = self.root / "ru" / "replies"
        path.write_text("yes\tда\tda\nno\tнет\tnet\nall\tвсе\tvse\nquit\tвыход\tvykhod\n")
        (self.root / "translation-disabled").touch()
        prompt = self.module["localized_prompt"]
        translator = self.module["Translator"]("ru")
        display, replies = prompt("Modify task? (yes/no/all/quit) ", translator)
        self.assertTrue(display.endswith("(да [da]/нет [net]/все [vse]/выход [vykhod]) "))
        for prefix in ("в", "v", "3", "4"):
            self.assertNotIn(prefix, replies)
        for prefix in ("вс", "vs", "все", "vse"):
            self.assertEqual(replies[prefix], "all")
        for prefix in ("вы", "vy", "выход", "vykhod"):
            self.assertEqual(replies[prefix], "quit")

        # An exact spelling is still ambiguous when it prefixes another choice.
        path.write_text("yes\tда\tda\nno\tнет\tnet\nall\tдалее\tdalee\nquit\tвыход\tvykhod\n")
        translator = self.module["Translator"]("ru")
        _, replies = prompt("Modify task? (yes/no/all/quit) ", translator)
        for prefix in ("д", "d", "да", "da"):
            self.assertNotIn(prefix, replies)
        self.assertEqual(replies["дал"], "all")
        self.assertEqual(replies["dal"], "all")
        _, replies = prompt("Modify task? (yes/no) ", translator)
        self.assertEqual(replies["да"], "yes")
        self.assertEqual(replies["da"], "yes")

    def test_prompt_spacing_with_multiword_choices(self):
        (self.root / "fr").mkdir()
        (self.root / "translation-disabled").touch()
        path = self.root / "fr" / "replies"
        path.write_text("yes\toui\nno\tnon\nall\ttoutes les tâches\nquit\tquitter\n")
        translator = self.module["Translator"]("fr")
        prompt = self.module["localized_prompt"]
        display, _ = prompt("Modify task? (yes/no) ", translator)
        self.assertTrue(display.endswith("(oui/non) "))
        display, replies = prompt("Modify task? (yes/no/all/quit) ", translator)
        self.assertTrue(display.endswith("(oui / non / toutes les tâches / quitter) "))
        self.assertEqual(replies["toutes les"], "all")

        path.write_text("yes\toui\tbien sûr\nno\tnon\nall\ttout\nquit\tquitter\n")
        translator = self.module["Translator"]("fr")
        display, replies = prompt("Modify task? (yes/no) ", translator)
        self.assertTrue(display.endswith("(oui [bien sûr] / non) "))
        self.assertEqual(replies["bien s"], "yes")

    def test_incomplete_prompt_choices(self):
        (self.root / "ru").mkdir()
        path = self.root / "ru" / "replies"
        path.write_text("yes\tда\tda\n")
        with self.assertRaisesRegex(ValueError, "Incomplete confirmation choices"):
            self.module["Translator"]("ru")

    def test_boundaries(self):
        self.translate(["Created task 1.", "", "No matches."])
        self.assertEqual(self.api.call_count, 2)
        self.assertEqual(self.api.call_args.args[0], "No matches.")

    def test_invalid(self):
        self.api.side_effect = lambda *args: "oops"
        lines = ["Created task 1.", "No matches.", "", "No tasks specified."]
        self.assertEqual(self.translate(lines), lines)
        self.assertEqual(self.api.call_count, 1)

    def test_timeout(self):
        import sys
        runtime = self.root / "translator/bin"
        runtime.mkdir(parents=True)
        (runtime / "python").symlink_to(sys.executable)
        (self.root / "translate.py").write_text("import time; time.sleep(8)")
        api = self.module["request_translation"]
        self.api.side_effect = api
        start = time.monotonic()
        lines = ["No matches.", "", "No tasks specified."]
        self.assertEqual(self.translate(lines), lines)
        self.assertGreaterEqual(time.monotonic() - start, 1.9)
        self.assertLess(time.monotonic() - start, 2.5)
        self.assertEqual(self.api.call_count, 1)

    def test_dispatch(self):
        (self.root / "taskrc").touch()
        (self.root / "locale").symlink_to(Path("dottaskslashtasklocale/fr").resolve())
        action = Mock(return_value=0)
        self.module["main"].__globals__["run_with_translation"] = action
        with patch("sys.stdout.isatty", return_value=True), patch("sys.stderr.isatty", return_value=False), patch("subprocess.run"):
            for args in (["export"], ["_aliases"], ["count"], ["_get"], ["execute"]):
                self.module["main"](args)
            action.assert_not_called()
            self.module["main"](["ajoute", "private"])
            action.assert_called_once()
        self.api.assert_not_called()

    def test_unknown_message(self):
        uuid = "79ea7921-9aab-45fe-ae61-a788ecb81587"
        line = f"New task event for {uuid}."
        self.assertEqual(self.translate([line]), [line.replace("task", "tâche")])
        self.api.assert_called_once_with("New task event for 999.", "fr", ANY)

    def test_report_stderr(self):
        import os
        import subprocess
        import sys
        import tty

        (self.root / "taskrc").touch()
        (self.root / "locale").symlink_to(Path("dottaskslashtasklocale/fr").resolve())
        popen = subprocess.Popen

        def fake_task(command, **streams):
            self.assertNotIn("stdout", streams)
            self.assertIn("stderr", streams)
            return popen([sys.executable, "-c",
                          "import sys; print('Private report'); "
                          "print('No task found.', file=sys.stderr); sys.exit(7)"],
                         stdout=report, **streams)

        master, slave = os.openpty()
        self.addCleanup(os.close, master)
        tty.setraw(slave)
        with os.fdopen(slave, "w") as terminal, tempfile.TemporaryFile() as report, \
                patch("sys.stderr", terminal), patch("sys.stdout.isatty", return_value=True), \
                patch("subprocess.Popen", side_effect=fake_task):
            for command in (["export"], ["count"], ["ids"], ["custom"]):
                self.assertEqual(self.module["main"](command), 7)
            report.seek(0)
            self.assertEqual(report.read(), b"Private report\n" * 4)
            os.set_blocking(master, False)
            self.assertEqual(os.read(master, 4096).decode(), "No tâche found.\n" * 4)
        self.assertEqual(self.api.call_args_list, [call("No task found.", "fr", ANY)] * 4)

    def test_numeric_fidelity(self):
        for original, changed in [("123", "1234"), ("-3", "3"), ("+7", "7"),
                                  ("3.25", "3,26"), ("0.50", "0,5"), ("1.2.3", "1,2,3"), ("0.00", "0"), ("007", "7"),
                                  ("1e-5", "1e5"), ("23 23", "23"), ("10", "10 5"),
                                  ("1", ""), ("1,000", "1000"), (".7", "0.7")]:
            with self.subTest(original=original):
                self.api.side_effect = lambda *args: ["Valeur " + changed]
                line = "Value " + original
                self.assertEqual(self.translate([line]), [line])
                self.assertEqual(self.api.call_args.args[0], line)

    def test_independent_lines_and_reordering(self):
        lines = ["From 2 to 999.", "Created task 22.", "Deleted task 3."]
        self.api.side_effect = lambda *args: ["Vers 999 depuis 2.", "22.", "Supprimé 30."]
        self.assertEqual(self.translate(lines), ["Vers 999 depuis 2.", *lines[1:]])

    def test_private_collision_and_reordering(self):
        line = "Moved task 999 'private 78' from 79ea7921-9aab-45fe-ae61-a788ecb81587 to 23."
        self.api.side_effect = lambda *args: ["De 997 vers 23 pour 998 tâche 999."]
        self.assertEqual(self.translate([line]), [
            "De 79ea7921-9aab-45fe-ae61-a788ecb81587 vers 23 pour 'private 78' tâche 999."])
        self.api.assert_called_once_with("Moved task 999 998 from 997 to 23.", "fr", ANY)

    def test_absent_runtime(self):
        self.api.side_effect = self.module["request_translation"]
        self.assertEqual(self.translate(["Created task 4."]), ["Created task 4."])

    def test_two_descriptions(self):
        line = "Changed 'old name' to 'new name'."
        self.assertEqual(self.translate([line]), [line])
        self.api.assert_called_once_with("Changed 999 to 998.", "fr", ANY)

    def test_number_spelling_in_request(self):
        line = "Values: -999 0 1 999 -3.25 0.00 .7 1.98 20.30 123456e7."
        self.assertEqual(self.translate([line]), [line])
        self.api.assert_called_once_with(line, "fr", ANY)

    def test_damaged_private_placeholder(self):
        self.api.side_effect = lambda *args: ["Tâche 1 998."]
        line = "Task 1 'private'."
        self.assertEqual(self.translate([line]), [line])

    def test_information_dispatch(self):
        link = self.root / "locale"
        for lang, alias in zip(("fr", "es", "eo", "it", "ru"),
                               ("informations", "información", "informoj", "informazioni", "сведения")):
            link.symlink_to(Path("dottaskslashtasklocale", lang).resolve())
            mode = self.module["stdout_mode"]
            for args in (["1"], ["1", alias], ["info"], ["1", "information"]):
                self.assertEqual(mode(args), "info")
            self.assertEqual(mode(["1", "list"]), "footer")
            self.assertEqual(mode(["1", "done"]), "action")
            link.unlink()

    def test_spanish_progress_and_log(self):
        pack = Path("dottaskslashtasklocale/es").resolve()
        for name in ("es", "locale"):
            (self.root / name).symlink_to(pack)
        translator = self.module["Translator"]("es")
        progress = translator.translate([
            "The project 'casa2' has changed.  Project 'casa2' is 0% complete (1 task remaining).",
            "Project 'pending' is 100% complete (0 of 1 tasks remaining).",
        ])
        self.assertEqual(progress, [
            "El proyecto 'casa2' ha cambiado. El proyecto 'casa2' está completado al 0 %. Queda 1 tarea.",
            "El proyecto 'pending' está completado al 100 %. Quedan 0 tareas de un total de 1.",
        ])
        messages = ["Due set to '2026-12-17 00:00:00'.",
                    "Due changed from '2026-12-17' to '2026-12-18'.", "Due deleted.",
                    "Status set to 'pending'.", "Status changed from 'pending' to 'completed'.",
                    "Project set to 'pending'.", "Tag 'pending' added."]
        lines = ["Date                Modification"] + [" " * 20 + m for m in messages]
        log = self.module["information"](lines, translator)
        self.assertEqual([line.strip() for line in log[1:]], [
            "Se fijó el vencimiento para el '2026-12-17 00:00:00'.",
            "El vencimiento cambió del '2026-12-17' al '2026-12-18'.",
            "Se eliminó la fecha de vencimiento.",
            "Se estableció el estado 'pendiente'.",
            "El estado cambió de 'pendiente' a 'completada'.",
            "Se estableció el proyecto 'pending'.", "Se añadió la etiqueta 'pending'."])
        self.assertNotIn(",Marca", (pack / "taskrc").read_text())
        self.api.assert_not_called()

    def test_spanish_report_alignment(self):
        (self.root / "es").symlink_to(Path("dottaskslashtasklocale/es").resolve())
        t = self.module["Translator"]("es")
        projects = ["Project Tasks", "------- -----", "casa        2"]
        history = ["Year Month    Added Completed Deleted Net", "2026 December     3         1       0   2",
                   "     Average      3         1       0   2"]
        for color in (False, True):
            def style(rows):
                if not color:
                    return rows
                return [re.sub(r"\S+", lambda m: "\033[4m" + m[0] + "\033[0m", row) for row in rows]
            def plain(rows):
                return [self.module["COLOR"].sub("", row) for row in rows]
            self.assertEqual(plain(self.module["structured_output"](style(projects), "projects", t)),
                             ["Proy.   Tareas", "------- ------", "casa         2"])
            self.assertEqual(plain(self.module["report_lines"](style(history), "history", "es")),
                             ["Año  Mes      Altas    Hechas   Bajas Neto",
                              "2026 dic          3         1       0    2",
                              "     Media        3         1       0    2"])

    def test_information_cells(self):
        (self.root / "locale").symlink_to(Path("dottaskslashtasklocale/fr").resolve())
        lines = [
            "Name          Value",
            "Description   Project changed from 'Old' to 'New'.",
            "              private annotation 78",
            "\033[4mProject      \033[0m Home",
            "UUID          79ea7921-9aab-45fe-ae61-a788ecb81587",
            "",
            "    tags              0.8 *    1 =    0.8",
            "",
            "Date                Modification",
            "2026-12-16 13:25:08 Tag 'Home' added.",
            "                    Due changed from '2026-12-17",
            "                    00:00:00'.",
        ]
        self.api.side_effect = lambda *args: ["Étiquette 999 ajoutée."]
        output = self.module["information"](lines, self.module["Translator"]("fr"))
        self.api.assert_called_once_with("Tag 999 added.", "fr", ANY)
        self.assertEqual(output[1:3], lines[1:3])
        self.assertEqual(output[3], "\033[4mProjet       \033[0m Home")
        self.assertEqual(output[4], lines[4])
        self.assertIn("étiquettes", output[6])
        self.assertEqual(output[6].index("*"), lines[6].index("*"))
        self.assertEqual(output[9], "2026-12-16 13:25:08 Étiquette 'Home' ajoutée.")
        self.assertEqual(output[10:], lines[10:])

    def test_report_labels(self):
        report = self.module["report_lines"]
        for lang in ("fr", "es", "it", "eo", "ru"):
            with self.subTest(lang=lang):
                (self.root / lang).symlink_to(Path("dottaskslashtasklocale", lang).resolve())
                rows = ["Project Remaining Avg age Complete 0%       100%",
                        "December        5     12d      40%", "1 projects"]
                result = report(rows, "summary", lang)
                self.assertEqual(result[1], rows[1])
                self.assertNotIn("Remaining", result[0])
                self.assertEqual(result[-1].split()[0], "1")
                hist = ["Year Month Added Completed Deleted Net", "2026 December +++---",
                        "Legend: + Added, X Completed, - Deleted"]
                history = report(hist, "history", lang)
                self.assertNotIn("December", history[1])
                self.assertTrue(history[1].endswith("+++---"))
                self.assertNotIn("Legend:", history[2])
                chart = ["    Daily Burndown", "2 | XXXXXX", "    Nov    Dec",
                         "  Net Fix Rate:         0.1/d", "  Estimated completion: 2026-12-24 (7d)"]
                result = report(chart, "burndown", lang)
                self.assertEqual(chart[1], result[1])
                self.assertNotIn("Burndown", result[0])
                self.assertTrue(result[-2].endswith("0.1/d"))
                self.assertTrue(result[-1].endswith("2026-12-24 (7d)"))
        self.api.assert_not_called()

    def test_esperanto_messages(self):
        (self.root / "eo").symlink_to(Path("dottaskslashtasklocale/eo").resolve())
        (self.root / "locale").symlink_to("eo")
        self.assertEqual(self.module["stdout_mode"](["brulo.monata"]), "burndown")
        self.assertEqual(self.module["stdout_mode"](["resumo"]), "summary")
        self.assertEqual(self.module["stdout_mode"](["ghistory.annual"]), "history")
        translate = self.module["Translator"]("eo").translate
        self.assertEqual(translate(["Deleted 1 task.", "Completed 23 tasks.",
                                    "Completed task 999 'private 12'.", "No tasks specified."]),
                         ["1 tasko forigita.", "23 taskoj finitaj.",
                          "Tasko 999 'private 12' finita.", "Neniuj taskoj specifitaj."])
        self.api.assert_not_called()
        translate(["An unfamiliar message."])
        self.api.assert_called_once()

    def test_all_message_packs(self):
        for lang in ("eo", "es", "fr", "it", "ru"):
            with self.subTest(lang=lang):
                (self.root / lang).symlink_to(Path("dottaskslashtasklocale", lang).resolve())
                translator = self.module["Translator"](lang)
                rows = (self.root / lang / "messages").read_text(encoding="utf-8").splitlines()
                self.assertEqual(len(translator.messages), len(rows), "duplicate message pattern")
                self.assertIn("Completed {} task.", translator.messages)
                for english, localized in translator.messages.items():
                    values = list(range(731, 731 + english.count("{}")))
                    self.assertEqual(localized.count("{}"), len(values))
                    self.assertEqual(translator.translate([english.format(*values)]),
                                     [localized.format(*values)])
                uuid = "79ea7921-9aab-45fe-ae61-a788ecb81587"
                original = f"Completed task 7 '{uuid}'."
                result = translator.translate([original])[0]
                self.assertNotEqual(result, original)
                self.assertIn(uuid, result)
        self.api.assert_not_called()

    def test_glossary_context(self):
        apply = self.module["apply_glossary"]
        for lang, wrong, expected in [
            ("fr", "3 allumettes", "3 correspondances"),
            ("it", "3 partite", "3 corrispondenze"),
            ("es", "3 partidos", "3 coincidencias"),
            ("ru", "3 матча", "3 совпадения"),
            ("eo", "3 matĉojn", "3 kongruojn"),
        ]:
            rules = self.module["read_glossary"](Path("dottaskslashtasklocale", lang, "glossary"))
            for sentence in ("Found 3 matches.", "The search has 3 matches left."):
                self.assertEqual(apply(sentence, wrong, rules), expected)
            for sentence in ("This filter matches 3 tasks.", "Buy 3 boxes of matches.",
                             "We played 3 matches.", "There are 3 football matches."):
                self.assertEqual(apply(sentence, wrong, rules), wrong)

    def test_glossary_agreement(self):
        for lang, source, original, expected in [
            ("it", "The task was updated.", "Il compito è stato aggiornato.", "L’attività è stata aggiornata."),
            ("ru", "The task was deleted.", "Задание было удалено.", "Задача была удалена."),
            ("eo", "Found 12 matches.", "Trovis 12 matĉojn.", "Trovis 12 kongruojn."),
        ]:
            rules = self.module["read_glossary"](Path("dottaskslashtasklocale", lang, "glossary"))
            self.assertEqual(self.module["apply_glossary"](source, original, rules), expected)

    def test_glossary_and_model_output(self):
        lang = self.root / "fr"
        lang.mkdir()
        source = "Found 3 matches in '3 allumettes'."
        self.api.side_effect = lambda *args: ["Trouvé 3 allumettes dans 999."]
        self.assertEqual(self.translate([source]), ["Trouvé 3 allumettes dans '3 allumettes'."])
        (lang / "glossary").write_text("matches\tallumettes\tcorrespondances\n")
        translator = self.module["Translator"]("fr")
        self.assertEqual(translator.translate([source]), ["Trouvé 3 correspondances dans '3 allumettes'."])
        translator.glossary = [("matches", re.compile("allumettes"), "4 résultats")]
        self.assertEqual(translator.translate([source]), [source])

    def test_decimal_separator(self):
        source = ["Elapsed time: 0.50 seconds.", "Value -60,77 and +.25e-2."]
        self.api.side_effect = lambda *args: ["Tiempo transcurrido: 0,50 segundos.",
                                             "Valores +,25e-2 y -60.77."]
        expected = ["Tiempo transcurrido: 0,50 segundos.", "Valores +,25e-2 y -60.77."]
        self.assertEqual(self.module["Translator"]("es").translate(source), expected)
        self.api.assert_called_once()

    def test_decimal_duplicates_and_private_text(self):
        source = ["From 2.50 to 2.50 for 'amount 0,2'.", "Value 2.50, again 2.50."]
        self.api.side_effect = lambda *args: ["Pour 999 de 2,50 à 2.50.", "Valeur 2,50."]
        self.assertEqual(self.translate(source), ["Pour 'amount 0,2' de 2,50 à 2.50.", source[1]])

    def test_literal_tags_and_projects(self):
        for lang in ("eo", "es", "fr", "it", "ru"):
            with self.subTest(language=lang):
                root = Path("dottaskslashtasklocale", lang).resolve()
                (self.root / lang).symlink_to(root)
                link = self.root / "locale"
                link.symlink_to(root)
                t = self.module["Translator"](lang)
                info = ["Name          Value", "Status        Pending",
                        "Project       December", "Tags          Project Started Pending",
                        "Virtual tags  ACTIVE TODAY PENDING", "              PROJECT TAGGED",
                        "Description   Status Pending"]
                out = self.module["information"](info, t)
                self.assertNotIn("Pending", out[1])
                for before, after in zip(info[2:], out[2:]):
                    self.assertTrue(after.endswith(before[14:]))
                render = self.module["structured_output"]
                for mode, header, row in [
                    ("tags", "Tag     Count", "Started     2"),
                    ("projects", "Project  Tasks", "December     3"),
                    ("footer", "ID Project", " 1 December"),
                ]:
                    lines = [header, row, "", "3 tasks, 1 shown", ""]
                    result = render(lines, mode, t)
                    if mode == "projects":
                        self.assertEqual(result[1], "December" + "3".rjust(len(result[0]) - 8))
                    else:
                        self.assertEqual(result[1], row)
                    self.assertNotIn("shown", result[3])
                link.unlink()
        self.api.assert_not_called()

    def test_timesheet_literal_project(self):
        (self.root / "fr").symlink_to(Path("dottaskslashtasklocale/fr").resolve())
        lines = ["Wk  Date       Day ID       Action    Project  Due Task",
                 "W50 2026-12-15 Tue 866947ce Completed Completed     Tue",
                 "1 completed, 0 started."]
        out = self.module["structured_output"](lines, "timesheet", self.module["Translator"]("fr"))
        self.assertIn("Mar 866947ce Terminée", out[1])
        self.assertTrue(out[1].endswith("Completed     Tue"))
        self.assertNotIn("started", out[2])
        self.api.assert_not_called()

    def test_reference_syntax(self):
        (self.root / "fr").symlink_to(Path("dottaskslashtasklocale/fr").resolve())
        lines = ["Usage: task                 Runs rc.default.command, if specified.",
                 "       task add <mods>      Adds a new task",
                 "       task <filter> list   Most details of tasks", "",
                 "The general form of commands is:", "  task +Started project:December list"]
        out = self.module["structured_output"](lines, "help", self.module["Translator"]("fr"))
        joined = "\n".join(out)
        self.assertIn("task add <mods>", joined)
        self.assertIn("Ajoute une tâche", joined)
        self.assertIn("task <filter> list", joined)
        self.assertEqual(out[-1], lines[-1])
        self.api.assert_not_called()

    def test_diagnostic_literals_and_large_batches(self):
        line = "The task was loaded from /tmp/tasks.json for user@example.com."
        large = "A task. " * 90
        self.assertEqual(self.translate([line, large]),
                         [line.replace("The task", "The tâche"), large.replace("task", "tâche")])
        self.api.assert_called_once()
        query = self.api.call_args.args[0]
        for private in ("/tmp/tasks.json", "user@example.com"):
            self.assertNotIn(private, query)
        self.assertGreater(len(query.encode()), 500)

    def test_new_report_modes(self):
        (self.root / "locale").symlink_to(Path("dottaskslashtasklocale/fr").resolve())
        mode = self.module["stdout_mode"]
        for report in ("history.daily", "history.weekly", "ghistory.weekly", "ghistory.daily"):
            self.assertEqual(mode([report]), "history")
        for action in ("edit", "import", "import-v2", "purge"):
            self.assertEqual(mode([action]), "action")
        for args in ([], ["list"], ["+tag"], ["next"], ["project:December", "minimal"]):
            self.assertEqual(mode(args), "footer")
        for cmd in ("ids", "uuids", "count", "export", "_columns", "execute"):
            self.assertIsNone(mode([cmd]))

    def test_inline_formatting(self):
        line = "Unknown task attribute \033[31mPrivate\033[0m."
        self.assertEqual(self.translate([line]), [line.replace("task", "tâche")])
        self.api.assert_called_once_with("Unknown task attribute 999.", "fr", ANY)

    def test_styled_calendar(self):
        (self.root / "fr").symlink_to(Path("dottaskslashtasklocale/fr").resolve())
        calendar = ["January 2027", "\033[4mSu\033[0m Mo", "Legend: \033[32mtoday\033[0m"]
        out = self.module["structured_output"](calendar, "calendar", self.module["Translator"]("fr"))
        self.assertEqual(out[:2], ["Janvier 2027", "\033[4mDi\033[0m Lu"])
        self.assertIn("\033[32maujourd’hui\033[0m", out[-1])

    def test_command_and_filter_lines_bypass_inference(self):
        lines = [
            "  task   '(due < eom and priority != L)'  list",
            "tâche échéance:demain +Travail liste",
            "  $ task export | jq '.[] | .description'",
            "TASKRC=/tmp/a task project:Home list",
            "task rc.color=off list", "Run task 42 modify description:Something",
            "Try this: task 42 done", "man task-color",
            "Filter: milk or coffee", "Active filter: (red and blue) or green",
            "(due < eom and priority != L)", "project:Home or +garden",
            "Configuration override rc.context.read=project:A and +B",
            "  task   add -- a task with spaces",
            "Unknown task attribute \033[31mproject:Private\033[0m.",
            "Filter uses due.before:tomorrow and status:pending",
            "task '(/[Cc]at|[Dd]og/ or /[0-9]+/)' list",
        ]
        self.assertEqual(self.translate(lines), lines)
        self.api.assert_not_called()

    def test_quoted_command_preserves_spaces_and_operators(self):
        line = "For this task, run `task  +work  project:Home list`."
        self.assertEqual(self.translate([line]), [line.replace("this task", "this tâche")])
        self.api.assert_called_once_with("For this task, run 999.", "fr", ANY)

    def test_context_filter_and_help_alias(self):
        (self.root / "fr").symlink_to(Path("dottaskslashtasklocale/fr").resolve())
        t = self.module["Translator"]("fr")
        render = self.module["structured_output"]
        expression = "(due < eom and priority != L) or +work"
        table = ["Name  Type  Definition".ljust(60) + "Active",
                 ("home  read  " + expression).ljust(60) + "yes"]
        out = render(table, "context", t)
        self.assertIn(expression, out[1])
        syntax = "task project:Home  +Started  list"
        lines = ["Usage: task".ljust(30) + "Runs rc.default.command, if specified.",
                 "       custom".ljust(30) + "Aliased to 'task project:Home",
                 " " * 30 + "  +Started  list'", "", "The general form of commands is:",
                 "  " + syntax]
        out = render(lines, "help", t)
        self.assertIn("Aliased to", lines[1])
        self.assertIn("Alias de 'task project:Home", "\n".join(out))
        self.assertIn(lines[2], out)
        self.assertEqual(out[-1], lines[-1])
        self.api.assert_not_called()
