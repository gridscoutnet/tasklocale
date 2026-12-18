"""Exercise the wrapper and installer without reading the user's task database."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parent
PACKS = ROOT / "dottaskslashtasklocale"
# command, add, due tomorrow, pending, project, list, description heading, alternate
EXAMPLES = {
    "eo": ("tasko", "kreu", "limo:morgaŭ", "stato:nefinita", "projekto", "listo", "Priskribo", "novajxoj"),
    "es": ("tarea", "agrega", "vence:mañana", "estado:pendiente", "proyecto", "lista", "Descripción", "estadisticas"),
    "fr": ("tâche", "ajoute", "échéance:demain", "statut:enattente", "projet", "liste", "Description", "nouveautes"),
    "it": ("dafare", "aggiungi", "scadenza:domani", "stato:aperta", "progetto", "elenco", "Descrizione", "novita"),
    "ru": ("задача", "добавь", "срок:завтра", "статус:невыполнена", "проект", "список", "Описание", "spisok"),
}


class InputTests(unittest.TestCase):
    def test_french_today_aliases(self):
        translate = runpy.run_path(str(ROOT / "tasklocale"))["translate_argument"]
        terms = dict(row.split("\t") for row in (PACKS / "fr" / "columns").read_text().splitlines())
        for alias in ("aujourdhui", "hui"):
            with self.subTest(alias=alias):
                self.assertEqual(translate(f"échéance:{alias}", terms), "due:today")
        for spelling in ("aujourd'hui", "aujourd’hui"):
            with self.subTest(spelling=spelling):
                self.assertEqual(translate(f"échéance:{spelling}", terms), f"due:{spelling}")

    def test_pack_terms(self):
        translate = runpy.run_path(str(ROOT / "tasklocale"))["translate_argument"]
        for lang, (_, _, due, pending, project, _, _, _) in EXAMPLES.items():
            with self.subTest(lang=lang):
                rows = (PACKS / lang / "columns").read_text().splitlines()
                terms = dict(row.split("\t") for row in rows)
                self.assertEqual(len(terms), len(rows))
                field, value = pending.split(":")
                date, tomorrow = due.split(":")
                reverse = {v: k for k, v in terms.items()}
                for status in "pending completed deleted waiting recurring".split():
                    word = reverse["status:" + status].split(":")[1]
                    self.assertEqual(translate(field + ":" + word, terms), "status:" + status)
                for key, target in terms.items():
                    if key.startswith("."):
                        self.assertEqual(translate(project + key + ":" + value, terms),
                                         "project" + target + ":" + value)
                    if target in ("today", "tomorrow", "yesterday", "monday", "january"):
                        self.assertEqual(translate(date + ":" + key, terms), "due:" + target)
                self.assertEqual(translate(date + reverse[".before"] + ":" + tomorrow, terms),
                                 "due.before:tomorrow")
                self.assertEqual(translate(f"({pending} or ({due} and {project}:{value}))", terms),
                                 f"(status:pending or (due:tomorrow and project:{value}))")
                self.assertEqual(translate(pending + ")", terms), "status:pending)")
                self.assertEqual(translate(f'(description:"literal {pending}" or {pending})', terms),
                                 f'(description:"literal {pending}" or status:pending)')
                self.assertEqual(translate("rc.foo:" + pending, terms), "rc.foo:" + pending)
                self.assertEqual(translate("+" + value, terms), "+" + value)
                self.assertEqual(translate(field + reverse[".contains"] + ":" + value, terms),
                                 "status.contains:" + value)


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.config = self.home / ".task" / "tasklocale"
        self.rc = self.home / ".taskrc"
        self.rc.write_text(f"data.location={self.home}/data\ncolor=off\nconfirmation=off\n")
        self.env = dict(HOME=str(self.home), PATH=str(self.bin) + os.pathsep + os.environ["PATH"],
                        LANG="en_US.UTF-8")

    def invoke(self, *args):
        result = subprocess.run(args, env=self.env, cwd=self.home, text=True, capture_output=True,
                                stdin=subprocess.DEVNULL, timeout=15)
        self.assertEqual(result.returncode, 0, (args, result.stderr, result.stdout[:300]))
        return result

    def install(self, lang, *options):
        return self.invoke(ROOT / "install.sh", "--lang", lang, "--bin-dir", self.bin, *options)

    def test_upgrade_and_switch(self):
        self.install("fr", "--no-translation")
        self.install("fr", "--no-translation")
        self.assertEqual(self.rc.read_text().count("include ~/.task/tasklocale/taskrc"), 1)
        old = self.bin
        (old / "tache").unlink()
        (old / "tache").write_text("unrelated")
        (old / "tasko").symlink_to("elsewhere")
        self.bin = self.home / "other bin"
        self.install("ru", "--no-translation")
        self.assertFalse((old / "tâche").is_symlink())
        self.assertEqual((old / "tache").read_text(), "unrelated")
        self.assertEqual(os.readlink(old / "tasko"), "elsewhere")
        self.assertTrue((self.bin / "zadacha").is_symlink())
        self.install("es", "--no-translation")
        for name in ("задача", "zadacha"):
            self.assertFalse((self.bin / name).is_symlink())

    def test_unrelated_wrapper(self):
        path = self.bin / "tasklocale"
        path.write_text("unrelated")
        result = subprocess.run([ROOT / "install.sh", "--bin-dir", self.bin, "--lang", "eo",
                                 "--no-translation"], env=self.env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(path.read_text(), "unrelated")

    def test_download_failure(self):
        runtime = self.config / "translator/bin/python"
        runtime.parent.mkdir(parents=True)
        runtime.write_text("#!/bin/sh\nexit 0\n")
        runtime.chmod(0o755)
        curl = self.bin / "curl"
        curl.write_text('#!/bin/sh\ntouch "$HOME/download"\nexit 1\n')
        curl.chmod(0o755)
        self.install("es", "--no-translation")
        self.assertFalse((self.home / "download").exists())
        self.assertIn("Continuing with core", self.install("es").stderr)
        self.assertTrue((self.home / "download").exists())
        self.assertTrue((self.config / "translation-disabled").exists())
        self.assertIn("estado:pendiente", self.invoke(self.bin / "tarea", "--vocabulary").stdout)

    def test_dependency_failure(self):
        uv = self.bin / "uv"
        uv.write_text("#!/bin/sh\nexit 1\n")
        uv.chmod(0o755)
        self.assertIn("Continuing with core", self.install("es").stderr)
        self.assertIn("estado:pendiente", self.invoke(self.bin / "tarea", "--vocabulary").stdout)
        self.assertTrue((self.config / "translation-disabled").exists())
        module = runpy.run_path(str(ROOT / "tasklocale"))
        api = Mock()
        module["main"].__globals__.update(CONFIG=self.config, request_translation=api)
        lines = ["Unrecognized new message."]
        self.assertEqual(module["Translator"]("es").translate(lines), lines)
        api.assert_not_called()

    @unittest.skipUnless(shutil.which("task"), "Taskwarrior required")
    def test_terminal_confirmations(self):
        import errno
        import pty
        import select
        import sys
        import time

        self.rc.write_text(self.rc.read_text().replace("confirmation=off", "confirmation=on"))
        runtime = self.config / "translator/bin"
        runtime.mkdir(parents=True)
        (runtime / "python").symlink_to(sys.executable)
        examples = {
            "eo": (("jes", "ne", "ĉiuj [cxiuj, ciuj]", "haltu"), "NE", "hal", "ĴE", "CXI"),
            "es": (("sí [si]", "no", "todo", "interrumpir"), "N", "inter", "SÏ", "TO"),
            "fr": (("oui", "non", "tout", "quitter"), "NO", "QUIT", "ÓU", "TOU"),
            "it": (("sì [si]", "no", "tutto", "esci"), "N", "es", "SÎ", "TUT"),
            "ru": (("да [da]", "нет [net]", "все [vse]", "прервать [prervat]"), "NÉ", "прер", "Д", "VS"),
        }

        def interact(wrapper, arguments, marker, responses):
            master, slave = pty.openpty()
            process = subprocess.Popen([wrapper, *arguments], env=self.env, cwd=self.home,
                                       stdin=slave, stdout=slave, stderr=slave)
            os.close(slave)
            output = bytearray()
            position = 0
            sent = 0
            deadline = time.monotonic() + 10
            try:
                while time.monotonic() < deadline:
                    if not select.select([master], [], [], 0.1)[0]:
                        continue
                    try:
                        chunk = os.read(master, 4096)
                    except OSError as error:
                        if error.errno != errno.EIO:
                            raise
                        break
                    if not chunk:
                        break
                    output.extend(chunk)
                    index = output.find(marker.encode(), position)
                    if index >= 0 and sent < len(responses):
                        position = index + len(marker.encode())
                        os.write(master, (responses[sent] + "\n").encode())
                        sent += 1
                text = output.decode()
                self.assertEqual(sent, len(responses), text)
                return process.wait(timeout=1), text
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                os.close(master)

        for lang, (labels, no, quit, yes, all_tasks) in examples.items():
            with self.subTest(lang=lang):
                self.install(lang, "--no-translation")
                wrapper = self.bin / EXAMPLES[lang][0]
                two_choices = f"({' / '.join(labels[:2])}) "
                four_choices = f"({' / '.join(labels)}) "

                self.invoke(wrapper, "add", "first")
                self.invoke(wrapper, "add", "second")
                responses = ["y", "yes", "yesplease"]
                if lang in ("eo", "ru"):
                    responses.append("no")
                if lang == "ru":
                    responses.append("дa")
                responses.append(no)
                code, output = interact(wrapper, ["1", "delete"], two_choices, responses)
                self.assertEqual(code, 1, output)
                self.assertEqual(output.count(two_choices), len(responses))
                self.assertEqual(self.invoke(wrapper, "status:pending", "count").stdout.strip(), "2")
                responses = ["a", "all"]
                if lang != "fr":
                    responses.extend(["q", "quit"])
                responses.append(quit)
                code, output = interact(wrapper, ["1,2", "delete"], four_choices, responses)
                self.assertEqual(code, 1, output)
                self.assertEqual(output.count(four_choices), len(responses))
                self.assertEqual(self.invoke(wrapper, "status:pending", "count").stdout.strip(), "2")

                # Exercise the enabled path with a deterministic local model response.
                (self.config / "translate.py").write_text(
                    "import json, sys\n"
                    "json.dump([line.replace('Delete task', 'Localized delete') "
                    "for line in json.load(sys.stdin)], sys.stdout)\n"
                )
                (self.config / "translation-disabled").unlink()
                code, output = interact(wrapper, ["1", "delete"], two_choices, ["YES", yes + "x", yes])
                self.assertEqual(code, 0, output)
                self.assertEqual(output.count(two_choices), 3)
                self.assertIn("Localized delete", output)
                self.assertEqual(self.invoke(wrapper, "status:pending", "count").stdout.strip(), "1")
                self.invoke(wrapper, "add", "third")
                code, output = interact(wrapper, ["1,2", "delete"], four_choices, ["ALL", all_tasks])
                self.assertEqual(code, 0, output)
                self.assertEqual(output.count(four_choices), 2)
                self.assertEqual(self.invoke(wrapper, "status:pending", "count").stdout.strip(), "0")

        # Shared initials require a longer answer in either alphabet.
        (self.config / "ru" / "replies").write_text(
            "yes\tда\tda\nno\tнет\tnet\nall\tвсе\tvse\nquit\tвыход\tvykhod\n")
        self.invoke(wrapper, "add", "first")
        self.invoke(wrapper, "add", "second")
        marker = "(да [da] / нет [net] / все [vse] / выход [vykhod]) "
        code, output = interact(wrapper, ["1,2", "delete"], marker, ["v", "В", "vy"])
        self.assertEqual(code, 1, output)
        self.assertEqual(output.count(marker), 3)
        self.assertEqual(self.invoke(wrapper, "status:pending", "count").stdout.strip(), "2")
        code, output = interact(wrapper, ["1,2", "delete"], marker, ["v", "ВС"])
        self.assertEqual(code, 0, output)
        self.assertEqual(output.count(marker), 2)
        self.assertEqual(self.invoke(wrapper, "status:pending", "count").stdout.strip(), "0")

    @unittest.skipUnless(shutil.which("task"), "Taskwarrior required")
    def test_all_languages(self):
        for lang, (cmd, add, due, status, project, report, heading, alt) in EXAMPLES.items():
            with self.subTest(lang=lang):
                self.install(lang, "--no-translation")
                wrapper = self.bin / cmd
                vocab = dict(line.split() for line in self.invoke(wrapper, "--vocabulary").stdout.splitlines())
                self.assertEqual(vocab[status], "status:pending")
                self.assertEqual(vocab[report], "list")
                self.assertIn(alt, self.invoke(wrapper, "_commands").stdout.splitlines())
                self.assertIn(status, self.invoke(wrapper, "_columns").stdout.splitlines())
                commands = set(self.invoke("task", "_commands").stdout.splitlines())
                public = {c for c in commands if not c.startswith("_")}
                identical = {"version", "purge"} if lang == "fr" else set()
                self.assertFalse(public - set(vocab.values()) - identical)
                literal = f"{status} {report} +PRIVATE {due}"
                name = status.split(":")[1]
                self.invoke(wrapper, add, due, project + ":" + name, "+" + name, "--", literal)
                selection = project + ":" + name
                rows = json.loads(self.invoke(wrapper, selection, status, "export").stdout)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["description"], literal)
                self.assertEqual(rows[0]["tags"], [name])
                self.assertIn("due", rows[0])
                output = self.invoke(wrapper, selection, f"({status} or status:completed)", report).stdout
                self.assertIn(heading, output)
                settings = dict(line.split("=", 1) for line in self.invoke("task", "_show").stdout.splitlines()
                                if "=" in line)
                labels = [line.split("=", 1) for line in (PACKS / lang / "taskrc").read_text().splitlines()
                          if line.startswith("report.") and ".labels=" in line]
                self.assertEqual(len(labels), 17)
                for key, value in labels:
                    self.assertEqual(settings[key], value)
                    columns = settings[key[:-6] + "columns"]
                    self.assertEqual(len(columns.split(",")), len(value.split(",")), key)
