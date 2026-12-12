"""Download and run the pinned Potion static embedding model with plain Python."""

from array import array
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
from tempfile import NamedTemporaryFile
from unicodedata import combining, normalize
from urllib.request import urlopen


MODEL_ID = "minishlab/potion-base-2M"
MODEL_REVISION = "389b9f64be5aa4ae7a6bc6fe95ef20ce485ae5da"
MODEL_DIR = Path(__file__).resolve().parent / ".models" / "potion-base-2M"
FILE_DIGESTS = {
    "model.safetensors": "f95ffde02ad06f63ae38eb9d400038cd5ccaf8411ec3cb650c6025113f96cbb8",
    "tokenizer.json": "e67e803f624fb4d67dea1c730d06e1067e1b14d830e2c2202569e3ef0f70bb50",
}


def verify_file(filename: str, contents: bytes) -> bytes:
    if hashlib.sha256(contents).hexdigest() != FILE_DIGESTS[filename]:
        raise ValueError(f"Unexpected checksum for {filename}")
    return contents


def download_model(directory: Path = MODEL_DIR) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for filename in FILE_DIGESTS:
        destination = directory / filename
        if destination.is_file():
            try:
                verify_file(filename, destination.read_bytes())
            except ValueError:
                pass
            else:
                continue

        url = f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}/{filename}"
        with urlopen(url, timeout=30) as response:
            contents = verify_file(filename, response.read(8_000_000))
        with NamedTemporaryFile(dir=directory, delete=False) as temporary:
            temporary.write(contents)
            temporary_path = Path(temporary.name)
        try:
            temporary_path.replace(destination)
        finally:
            temporary_path.unlink(missing_ok=True)


class StaticTextEmbedder:
    """Pool pretrained WordPiece vectors and normalize for cosine search."""

    def __init__(self, directory: Path = MODEL_DIR):
        tokenizer = verify_file("tokenizer.json", (directory / "tokenizer.json").read_bytes())
        self.vocab = json.loads(tokenizer)["model"]["vocab"]

        model = verify_file("model.safetensors", (directory / "model.safetensors").read_bytes())
        header_size = struct.unpack_from("<Q", model)[0]
        header_end = 8 + header_size
        tensor = json.loads(model[8:header_end])["embeddings"]
        count, self.dimension = tensor["shape"]
        start, end = tensor["data_offsets"]
        self.vectors = array("f")
        self.vectors.frombytes(model[header_end + start:header_end + end])
        if sys.byteorder == "big":
            self.vectors.byteswap()
        if count != len(self.vocab) or len(self.vectors) != count * self.dimension:
            raise ValueError("Embedding weights do not match the vocabulary")

    def _wordpieces(self, word: str) -> list[int]:
        if len(word) > 100:
            return []
        if word in self.vocab:
            return [self.vocab[word]]

        pieces = []
        start = 0
        while start < len(word):
            prefix = "##" if start else ""
            for end in range(len(word), start, -1):
                piece = prefix + word[start:end]
                if piece in self.vocab:
                    pieces.append(self.vocab[piece])
                    start = end
                    break
            else:
                return []
        return pieces

    def embed(self, text: str) -> tuple[float, ...]:
        # The prototype uses English words and digits, including section numbers.
        plain_text = "".join(char for char in normalize("NFD", text.lower()) if not combining(char))
        words = re.findall(r"[a-z0-9]+", plain_text)
        pooled = [0.0] * self.dimension
        for word in words:
            for token in self._wordpieces(word):
                start = token * self.dimension
                for column, weight in enumerate(self.vectors[start:start + self.dimension]):
                    pooled[column] += weight
        # The mean and sum give the same vector after L2 normalization.
        length = math.sqrt(sum(weight * weight for weight in pooled))
        return tuple(weight / length for weight in pooled) if length else ()


if __name__ == "__main__":
    download_model()
    print(f"Verified {MODEL_ID} in {MODEL_DIR}")
