"""Build the FastEmbed ONNX corpus matrix cache in small memory-safe batches.

Matches the exact row ordering and metadata schema expected by
``evaluation.embeddings.load_or_build_corpus_matrix`` without hitting ONNXRuntime's
single-batch attention OOM on long FAA SDR narratives.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from evaluation.corpus import load_sdr_raw
from evaluation.embeddings import (
    DEFAULT_MODEL,
    EMBED_DIM,
    EmbeddingBackend,
    corpus_cache_meta,
    doc_text,
)


def build_cache(
    raw_dir: Path = Path("data/raw"),
    cache_dir: Path = Path("data/evaluation"),
    model_name: str = DEFAULT_MODEL,
) -> Path:
    from fastembed import TextEmbedding

    corpus = load_sdr_raw(raw_dir)
    corpus = (
        corpus[corpus["_submitted_dt"].notna()]
        .sort_values("_submitted_dt")
        .reset_index(drop=True)
    )
    texts = [doc_text(row) for _, row in corpus.iterrows()]
    n = len(texts)
    print(f"Loaded {n} corpus docs; encoding with {model_name}...", flush=True)

    backend = EmbeddingBackend(kind="fastembed", model_name=model_name)
    meta = corpus_cache_meta(corpus, backend)
    cache_dir.mkdir(parents=True, exist_ok=True)
    model_slug = model_name.replace("/", "_")
    vec_path = cache_dir / f"embeddings_fastembed_{model_slug}.npy"
    meta_path = cache_dir / f"embeddings_fastembed_{model_slug}.meta.json"

    if vec_path.is_file() and meta_path.is_file():
        try:
            if json.loads(meta_path.read_text(encoding="utf-8")) == meta:
                print(f"Cache already up-to-date: {vec_path}", flush=True)
                return vec_path
        except Exception:
            pass

    # Sort indices by length so short batches don't get padded to 512 tokens,
    # keeping Attention buffer allocations tiny on Windows/CPU.
    order = sorted(range(n), key=lambda i: len(texts[i]))
    matrix = np.zeros((n, EMBED_DIM), dtype=np.float32)

    embedder = TextEmbedding(model_name=model_name)
    t0 = time.perf_counter()
    pos = 0
    while pos < n:
        max_len = len(texts[order[min(n - 1, pos + 31)]])
        if max_len <= 350:
            bs = 32
        elif max_len <= 900:
            bs = 12
        else:
            bs = 4
        chunk_idx = order[pos : pos + bs]
        chunk_texts = [texts[i] for i in chunk_idx]
        vecs = np.asarray(list(embedder.embed(chunk_texts, batch_size=bs)), dtype=np.float32)
        for j, orig_idx in enumerate(chunk_idx):
            matrix[orig_idx] = vecs[j]
        pos += len(chunk_idx)
        if pos % 10000 < bs or pos == n:
            elapsed = time.perf_counter() - t0
            print(f"  encoded {pos}/{n} ({pos * 100 / n:.1f}%) in {elapsed:.1f}s", flush=True)

    np.save(vec_path, matrix)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Saved {vec_path} ({vec_path.stat().st_size / (1024*1024):.1f} MB)", flush=True)
    return vec_path


if __name__ == "__main__":
    build_cache()
