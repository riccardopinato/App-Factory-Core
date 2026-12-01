#!/usr/bin/env python3
"""Opt-in local Qwen batch harness; one reused llama.cpp model per bounded session.

Does not start a GPU server, download a model, use a paid API or approve output.
Domain-specific QA, provenance/rights and publication gates stay with consumer.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
import time
from typing import Callable

PROMPT_REVISION = "app-factory-fasttrack4-local-qwen-v1"
MAX_INPUT = 24_000
MAX_OUTPUT = 1200


def _hash(value: object) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


class OfflineQwenBatch:
    def __init__(self, model_file: Path, *,
                 loader: Callable | None = None,
                 context: int = 4096,
                 max_tokens: int = 740,
                 gpu_layers: int = 0):
        self.model_file = Path(model_file)
        if self.model_file.suffix.lower() != ".gguf":
            raise ValueError("LOCAL_GGUF_MODEL_REQUIRED")
        if not (1024 <= context <= 8192) or not (32 <= max_tokens <= MAX_OUTPUT):
            raise ValueError("UNSAFE_INFERENCE_LIMITS")
        if not (0 <= gpu_layers <= 80):
            raise ValueError("UNSAFE_GPU_LAYER_LIMIT")
        self.loader = loader
        self.context = context
        self.max_tokens = max_tokens
        self.gpu_layers = gpu_layers
        self.model = None
        self.model_loads = 0
        self.executed = 0
        self.reused = 0
        self.failed = 0
        self._model_hash = None
        self._model_stat = None

    def _model_sha256(self):
        """One checked local model digest per session; no downloaded model."""
        if not self.model_file.is_file():
            return None
        stat = self.model_file.stat()
        witness = (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)
        if self._model_hash is not None:
            if witness != self._model_stat:
                raise ValueError("MODEL_MUTATED_DURING_LIVE_SESSION")
            return self._model_hash
        h = hashlib.sha256()
        with self.model_file.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(chunk)
        final = self.model_file.stat()
        if witness != (final.st_dev, final.st_ino, final.st_size, final.st_mtime_ns):
            raise ValueError("MODEL_CHANGED_WHILE_HASHING")
        self._model_hash = h.hexdigest()
        self._model_stat = witness
        return self._model_hash

    def _model(self):
        if self.model is not None:
            return self.model
        if not self.model_file.is_file():
            raise FileNotFoundError("USER_PROVIDED_LOCAL_MODEL_NOT_FOUND")
        if self.loader is None:
            from llama_cpp import Llama
            self.loader = Llama
        # CPU is default; GPU layer offload is opt-in and local-only.
        self.model = self.loader(model_path=str(self.model_file),
                                 n_ctx=self.context,
                                 n_gpu_layers=self.gpu_layers,
                                 verbose=False)
        self.model_loads += 1
        return self.model

    def process(self, tasks: list[dict],
                existing: dict[str, dict] | None = None,
                limit: int = 100) -> dict:
        if limit < 1 or limit > 100:
            raise ValueError("UNSAFE_BATCH_SIZE")
        if len(tasks) > limit:
            raise ValueError("BATCH_EXCEEDS_BOUNDED_LIMIT")
        existing = existing or {}
        model_digest = self._model_sha256()
        result = {}
        for task in tasks:
            key = task.get("key")
            source_hash = task.get("sourceSha256")
            prompt = task.get("prompt")
            if (not isinstance(key, str) or not key or key in result
                    or not isinstance(source_hash, str)
                    or not re.fullmatch(r"[a-f0-9]{64}", source_hash)
                    or not isinstance(prompt, str) or not prompt.strip()
                    or len(prompt) > MAX_INPUT):
                raise ValueError("INVALID_SOURCE_BOUND_TASK")
            identity = _hash({"revision": PROMPT_REVISION, "key": key,
                              "sourceSha256": source_hash, "prompt": prompt,
                              "modelSha256": model_digest, "context": self.context,
                              "maxTokens": self.max_tokens,
                              "gpuLayers": self.gpu_layers,
                              "temperature": 0.15, "topP": 0.85})
            stored = existing.get(key)
            if (isinstance(stored, dict) and stored.get("identity") == identity
                    and stored.get("status") == "DRAFT_REQUIRES_DOMAIN_QA"):
                result[key] = dict(stored)
                self.reused += 1
                continue
            try:
                begin = time.perf_counter()
                response = self._model().create_chat_completion(
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=self.max_tokens, temperature=0.15,
                    top_p=0.85)
                elapsed = round((time.perf_counter() - begin) * 1000)
                text = response["choices"][0]["message"]["content"].strip()
                if not isinstance(text, str) or not text:
                    raise ValueError("EMPTY_MODEL_OUTPUT")
                receipt = {"identity": identity,
                           "status": "DRAFT_REQUIRES_DOMAIN_QA",
                           "text": text,
                           "elapsedMs": elapsed,
                           "sourceSha256": source_hash,
                           "domainQaCompleted": False,
                           "rightsCertified": False,
                           "publicationAuthorized": False}
                self.executed += 1
            except (Exception) as exc:
                receipt = {"identity": identity,
                           "status": "HOLD_MODEL_ERROR",
                           "errorType": type(exc).__name__,
                           "sourceSha256": source_hash,
                           "domainQaCompleted": False,
                           "rightsCertified": False,
                           "publicationAuthorized": False}
                self.failed += 1
            result[key] = receipt
        return {"schemaVersion": 1, "promptRevision": PROMPT_REVISION,
                "records": result,
                "modelLoads": self.model_loads,
                "inferred": self.executed,
                "reused": self.reused,
                "held": self.failed,
                "remoteApiCalled": False,
                "runtimePublished": False}

