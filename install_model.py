"""Install only the CTranslate2 and SentencePiece files for the selected pack."""
import hashlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

MODELS = {
    "eo": ("1_5", "b6c13a02fce1fe93fd4a79fdbd68418469e411ed3c82c93365aef6fd222cccc5"),
    "es": ("1_0", "d698d0ef87ad70d5d184b7fa6965905bf4368f09a2bb9ffb165a79bac96af0c4"),
    "fr": ("1_9", "3a65ed83364f4e7b06e30f9dd823db1934899ed3ce839e63f46dc7b09dc797b4"),
    "it": ("1_0", "dde2180001a47904ecbbd688a41e35db8a040e4fd5b52e4f29b4bb499516ab32"),
    "ru": ("1_9", "591d743ae103752b88ffc38785c50421320f4eff93c8967e0d3d2e14d4e27811"),
}


def install(root, lang):
    version, digest = MODELS[lang]
    dest = root / lang
    if (dest / "model/model.bin").is_file() and (dest / "sentencepiece.model").is_file():
        return
    url = f"https://argos-net.com/v1/translate-en_{lang}-{version}.argosmodel"
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        archive = Path(tmp) / "model.zip"
        subprocess.run(["curl", "-fsSL", "--max-time", "300", "-o", str(archive), url], check=True)
        checksum = hashlib.sha256()
        with archive.open("rb") as source:
            for chunk in iter(lambda: source.read(1048576), b""):
                checksum.update(chunk)
        if checksum.hexdigest() != digest:
            sys.exit("Unexpected translation model checksum")
        # Finish extraction before publishing any files used to detect an install.
        staged = Path(tmp) / "pack"
        staged.mkdir()
        with zipfile.ZipFile(archive) as package:
            for entry in package.namelist():
                name = entry.partition("/")[2]
                if not entry.endswith("/") and (name == "sentencepiece.model" or name.startswith("model/")):
                    path = staged / name
                    path.parent.mkdir(exist_ok=True)
                    with package.open(entry) as source, path.open("wb") as target:
                        shutil.copyfileobj(source, target)
        (dest / "model").mkdir(exist_ok=True)
        for path in (staged / "model").iterdir():
            path.replace(dest / "model" / path.name)
        (staged / "sentencepiece.model").replace(dest / "sentencepiece.model")


if __name__ == "__main__":
    install(Path(sys.argv[1]), sys.argv[2])
