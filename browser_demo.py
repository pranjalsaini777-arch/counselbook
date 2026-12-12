"""Build a static deployment of the chatbot and adapt chat requests to Pyodide."""

import argparse
from io import BytesIO
from pathlib import Path
from shutil import copytree
from zipfile import ZipFile, ZIP_DEFLATED

from app import make_handler
from embeddings import FILE_DIGESTS, MODEL_ID, MODEL_REVISION
from hybrid_search import build_retrievers
from law_areas import load_libraries
from query_classifier import QueryClassifier, TRAINING_DATA, load_examples
import json

ROOT = Path(__file__).resolve().parent


def make_browser_handler():
    libraries, catalog = load_libraries()
    handler = make_handler(build_retrievers(libraries), QueryClassifier(load_examples(TRAINING_DATA)), catalog)

    class BrowserRequest(handler):
        def __init__(self, path, body=b""):
            self.path = path
            self.headers = {"Content-Length": str(len(body))}
            self.rfile = BytesIO(body)

        def _send(self, status, body, content_type):
            self.status, self.body = status, body

    return BrowserRequest


def answer_browser_chat(handler, payload: str) -> str:
    request = handler("/api/chat", payload.encode("utf-8"))
    request.do_POST()
    return request.body.decode("utf-8")


def build(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    request = make_browser_handler()("/")
    request.do_GET()
    page = request.body.decode("utf-8").replace('"/assets/', '"./assets/')
    page = page.replace('<script src="./assets/chat.js"', '<script src="./assets/demo.js" defer></script>\n  <script src="./assets/chat.js"')
    (output / "index.html").write_text(page, encoding="utf-8")
    (output / ".nojekyll").touch()
    assets = output / "assets"
    copytree(ROOT / "web", assets, dirs_exist_ok=True, ignore=lambda _, names: {"index.html"} & set(names))
    css = assets / "counselbook.css"
    css.write_text(css.read_text(encoding="utf-8").replace("url('/assets/fonts/", "url('./fonts/"), encoding="utf-8")
    (assets / "model.json").write_text(json.dumps({
        "files": list(FILE_DIGESTS),
        "base": f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}/",
    }), encoding="utf-8")
    with ZipFile(assets / "runtime.zip", "w", ZIP_DEFLATED) as runtime:
        for name in (
            "answers.py", "app.py", "browser_demo.py", "embeddings.py", "evidence.py",
            "hybrid_search.py", "law_areas.py", "legal_rag.py", "query_classifier.py", "text_features.py",
        ):
            runtime.write(ROOT / name, name)
        for file in sorted((ROOT / "data").iterdir()):
            if file.suffix in {".json", ".jsonl"}:
                runtime.write(file, file.relative_to(ROOT))
        for file in sorted((ROOT / "web").rglob("*")):
            if file.is_file() and file.name not in {"demo.js", "demo-worker.js"}:
                runtime.write(file, file.relative_to(ROOT))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
