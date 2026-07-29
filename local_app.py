"""Zero-cost local RAG demo server powered by Ollama.

Run `python local_app.py`, then open http://localhost:8080. Documents, vectors,
and answers stay on this computer. No AWS account or API key is used.
"""

from __future__ import annotations

import json
import math
import os
import re
import threading
import time
import uuid
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.parse import parse_qs, unquote, urlparse
from urllib.request import Request, urlopen

from pypdf import PdfReader

ROOT = Path(__file__).parent
WEB_DIR = ROOT / "local_web"
DATA_DIR = Path(os.getenv("LOCAL_RAG_DATA_DIR", ROOT / "local_data"))
UPLOAD_DIR = DATA_DIR / "uploads"
INDEX_PATH = DATA_DIR / "index.json"
JOBS_PATH = DATA_DIR / "jobs.json"
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "embeddinggemma")
GENERATION_MODEL = os.getenv("GENERATION_MODEL", "gemma3:4b")
LOCK = threading.Lock()


def _ensure_data_dirs():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    if not INDEX_PATH.exists():
        INDEX_PATH.write_text("[]", encoding="utf-8")
    if not JOBS_PATH.exists():
        JOBS_PATH.write_text("[]", encoding="utf-8")


def _load(path: Path):
    with LOCK:
        return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, content):
    with LOCK:
        path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 160) -> list[str]:
    """Break normalised text into overlapping chunks suitable for retrieval."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        if end < len(text):
            boundary = text.rfind(". ", start, end)
            if boundary > start + chunk_size // 2:
                end = boundary + 1
        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks


def cosine_similarity(first: list[float], second: list[float]) -> float:
    numerator = sum(left * right for left, right in zip(first, second))
    first_length = math.sqrt(sum(value * value for value in first))
    second_length = math.sqrt(sum(value * value for value in second))
    return numerator / (first_length * second_length) if first_length and second_length else 0.0


def ollama_request(endpoint: str, payload: dict, timeout: int = 180) -> dict:
    request = Request(
        f"{OLLAMA_HOST}{endpoint}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except URLError as error:
        raise RuntimeError("Cannot reach Ollama. Install Ollama, start it, and pull the required models.") from error


def embed(texts: list[str]) -> list[list[float]]:
    result = ollama_request("/api/embed", {"model": EMBEDDING_MODEL, "input": texts})
    embeddings = result.get("embeddings", [])
    if len(embeddings) != len(texts):
        raise RuntimeError("Ollama did not return embeddings for every document chunk.")
    return embeddings


def extract_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return path.read_text(encoding="utf-8", errors="replace")


def update_job(job_id: str, **changes):
    jobs = _load(JOBS_PATH)
    for job in jobs:
        if job["jobId"] == job_id:
            job.update(changes, updatedAt=int(time.time()))
            break
    _save(JOBS_PATH, jobs)


def process_document(job_id: str, path: Path, source_name: str):
    try:
        update_job(job_id, status="EXTRACTING")
        chunks = chunk_text(extract_text(path))
        if not chunks:
            raise ValueError("No extractable text was found. Use a text-based PDF or a .txt file.")
        update_job(job_id, status="INDEXING", chunkCount=len(chunks))
        vectors = embed(chunks)
        index = _load(INDEX_PATH)
        index.extend(
            {"id": str(uuid.uuid4()), "source": source_name, "text": text, "embedding": vector}
            for text, vector in zip(chunks, vectors)
        )
        _save(INDEX_PATH, index)
        update_job(job_id, status="COMPLETED")
    except Exception as error:  # Keep failure details visible in the local browser UI.
        update_job(job_id, status="FAILED", details=str(error))


def start_upload(filename: str, payload: bytes) -> dict:
    safe_name = Path(filename).name
    if not safe_name or Path(safe_name).suffix.lower() not in {".pdf", ".txt"}:
        raise ValueError("Only .pdf and .txt files are supported.")
    if len(payload) > 20 * 1024 * 1024:
        raise ValueError("Files must be 20 MB or smaller in local demo mode.")
    job_id = str(uuid.uuid4())
    path = UPLOAD_DIR / f"{job_id}-{safe_name}"
    path.write_bytes(payload)
    job = {"jobId": job_id, "sourceKey": safe_name, "status": "QUEUED", "createdAt": int(time.time()), "updatedAt": int(time.time())}
    jobs = _load(JOBS_PATH)
    jobs.insert(0, job)
    _save(JOBS_PATH, jobs)
    threading.Thread(target=process_document, args=(job_id, path, safe_name), daemon=True).start()
    return job


def answer_question(question: str) -> dict:
    question = question.strip()
    if not question:
        raise ValueError("Enter a question first.")
    index = _load(INDEX_PATH)
    if not index:
        raise ValueError("Upload and index a document before asking a question.")
    query_vector = embed([question])[0]
    ranked = sorted(
        ((cosine_similarity(query_vector, item["embedding"]), item) for item in index),
        key=lambda result: result[0],
        reverse=True,
    )[:4]
    context = "\n\n".join(f"[{item['source']}]\n{item['text']}" for _, item in ranked)
    prompt = (
        "Answer using only the supplied document context. If the answer is absent, say so clearly. "
        "Keep the answer concise and cite source names in square brackets.\n\n"
        f"CONTEXT:\n{context}\n\nQUESTION: {question}\nANSWER:"
    )
    result = ollama_request("/api/generate", {"model": GENERATION_MODEL, "prompt": prompt, "stream": False}, timeout=300)
    return {"answer": result.get("response", ""), "citations": sorted({item["source"] for _, item in ranked})}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def _json(self, value, status=HTTPStatus.OK):
        body = json.dumps(value).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/api/health":
            self._json({"ollamaHost": OLLAMA_HOST, "embeddingModel": EMBEDDING_MODEL, "generationModel": GENERATION_MODEL})
        elif route == "/api/jobs":
            self._json(_load(JOBS_PATH))
        else:
            super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if parsed.path == "/api/upload":
                filename = unquote(parse_qs(parsed.query).get("filename", [""])[0])
                self._json(start_upload(filename, self.rfile.read(content_length)), HTTPStatus.ACCEPTED)
            elif parsed.path == "/api/ask":
                payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
                self._json(answer_question(payload.get("question", "")))
            else:
                self._json({"error": "Unknown API route."}, HTTPStatus.NOT_FOUND)
        except (ValueError, RuntimeError) as error:
            self._json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
        except Exception as error:
            self._json({"error": f"Unexpected error: {error}"}, HTTPStatus.INTERNAL_SERVER_ERROR)


if __name__ == "__main__":
    _ensure_data_dirs()
    print("Local RAG demo: http://localhost:8080")
    print(f"Ollama models: embeddings={EMBEDDING_MODEL}, generation={GENERATION_MODEL}")
    ThreadingHTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
