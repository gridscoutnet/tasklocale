"""Run local inference in a disposable process bounded by the wrapper's deadline."""
import json
import sys
from pathlib import Path

import ctranslate2
import sentencepiece


def translate(folder, lines):
    tokenizer = sentencepiece.SentencePieceProcessor(model_file=str(folder / "sentencepiece.model"))
    engine = ctranslate2.Translator(str(folder / "model"), device="cpu", intra_threads=2)
    inputs = [tokenizer.encode(line, out_type=str) for line in lines]
    # Greedy decoding loses entire phrases with the Esperanto model.
    beam = 8 if folder.name == "eo" else 1
    results = engine.translate_batch(inputs, beam_size=beam, max_decoding_length=256)
    for result in results:
        pieces = result.hypotheses[0]
        text = "".join(pieces).replace("▁", " ").strip()
        yield "" if len(pieces) >= 256 or "<unk>" in text else text


if __name__ == "__main__":
    json.dump(list(translate(Path(sys.argv[1]), json.load(sys.stdin))), sys.stdout)
