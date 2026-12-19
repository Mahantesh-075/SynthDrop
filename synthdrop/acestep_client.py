"""Stdlib REST API client for a local ACE-Step 1.5 server with provenance logging."""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class AceStepError(RuntimeError):
    """Raised when the local ACE-Step API is unreachable, rejects input, or fails a job."""


def _sha256_file(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _validate_http_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise AceStepError(f"Unsupported URL (expected http or https): {url}")
    return url


def _origin(url: str) -> tuple[str, str]:
    parsed = urllib.parse.urlparse(url)
    return parsed.scheme.lower(), parsed.netloc.lower()


class AceStepClient:
    def __init__(
        self,
        base_url: str = "http://localhost:8001",
        api_key: str | None = None,
        timeout: int = 30,
    ) -> None:
        self.base_url = _validate_http_url(base_url).rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def _headers(self, json_body: bool = True, include_auth: bool = True) -> dict[str, str]:
        headers: dict[str, str] = {}
        if json_body:
            headers["Content-Type"] = "application/json"
        if include_auth and self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _request_json(
        self,
        method: str,
        endpoint: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            url,
            data=data,
            headers=self._headers(json_body=payload is not None),
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise AceStepError(
                f"Cannot reach ACE-Step API at {self.base_url}. "
                "Start it first with: uv run acestep-api"
            ) from exc

        if body.get("code", 200) != 200 or body.get("error"):
            raise AceStepError(f"ACE-Step API error: {body.get('error') or body}")
        return body

    def check_health(self) -> dict[str, Any]:
        return self._request_json("GET", "/health")

    def submit_task(
        self,
        prompt: str,
        lyrics: str = "",
        duration: float | None = None,
        bpm: int | None = None,
        key_scale: str = "",
        thinking: bool = True,
        model: str | None = None,
        seed: int | None = None,
        vocal_language: str = "en",
    ) -> str:
        payload: dict[str, Any] = {
            "prompt": prompt,
            "lyrics": lyrics,
            "thinking": thinking,
            "vocal_language": vocal_language,
            "audio_format": "wav",
            "batch_size": 1,
            "use_random_seed": seed is None,
        }
        if duration is not None:
            payload["audio_duration"] = duration
        if bpm is not None:
            payload["bpm"] = bpm
        if key_scale:
            payload["key_scale"] = key_scale
        if model:
            payload["model"] = model
        if seed is not None:
            payload["seed"] = seed

        resp = self._request_json("POST", "/release_task", payload)
        task_id = (resp.get("data") or {}).get("task_id")
        if not task_id:
            raise AceStepError(f"No task_id returned: {resp}")
        return str(task_id)

    def wait_for_result(
        self,
        task_id: str,
        poll_interval: float = 2.0,
        max_wait: float = 600.0,
    ) -> dict[str, Any]:
        deadline = time.monotonic() + max_wait
        while time.monotonic() < deadline:
            resp = self._request_json("POST", "/query_result", {"task_id_list": [task_id]})
            records = resp.get("data") or []
            record = next((r for r in records if r.get("task_id") == task_id), None)
            if record is None:
                time.sleep(poll_interval)
                continue

            status = record.get("status")
            if status == 1:
                raw_result = record.get("result", "[]")
                items = json.loads(raw_result) if isinstance(raw_result, str) else raw_result
                if not items:
                    raise AceStepError(f"Task {task_id} succeeded but returned no audio.")
                return items[0]
            if status == 2:
                raise AceStepError(f"Task {task_id} failed on server: {record}")

            time.sleep(poll_interval)

        raise AceStepError(
            f"Timed out waiting for task {task_id}. Resume later with --resume {task_id}"
        )

    def download_audio(self, file_path_url: str, dest: Path) -> Path:
        if file_path_url.startswith(("http://", "https://")):
            url = _validate_http_url(file_path_url)
        else:
            rel = file_path_url if file_path_url.startswith("/") else f"/{file_path_url}"
            url = _validate_http_url(f"{self.base_url}{rel}")

        # Never leak Bearer credentials to a different origin returned by the server.
        same_origin = _origin(url) == _origin(self.base_url)
        req = urllib.request.Request(
            url,
            headers=self._headers(json_body=False, include_auth=same_origin),
        )
        dest.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(req, timeout=120) as resp, dest.open("wb") as out:
            out.write(resp.read())
        return dest


def generate_and_record(
    release_dir: Path,
    client: AceStepClient,
    prompt: str,
    lyrics: str = "",
    duration: float | None = 120.0,
    bpm: int | None = None,
    model: str | None = None,
    seed: int | None = None,
    resume_task_id: str | None = None,
) -> Path:
    """Generate mix.wav via local ACE-Step 1.5 and write acestep-provenance.json."""
    release_dir = Path(release_dir)
    release_dir.mkdir(parents=True, exist_ok=True)
    client.check_health()

    task_id = resume_task_id or client.submit_task(
        prompt=prompt,
        lyrics=lyrics,
        duration=duration,
        bpm=bpm,
        model=model,
        seed=seed,
    )
    item = client.wait_for_result(task_id)

    mix_path = release_dir / "mix.wav"
    client.download_audio(str(item["file"]), mix_path)

    provenance = {
        "source": "acestep-1.5-local-api",
        "task_id": task_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dit_model": item.get("dit_model") or model or "acestep-v15-default",
        "lm_model": item.get("lm_model") or "",
        "seed_value": str(item.get("seed_value", seed if seed is not None else "")),
        "prompt": item.get("prompt") or prompt,
        "lyrics": item.get("lyrics") or lyrics,
        "metas": item.get("metas") or {},
        "mix_wav_sha256": _sha256_file(mix_path),
        "platform_url": "https://github.com/ACE-Music/ACE-Step-1.5",
        "license": "Apache-2.0 (local open-weights inference)",
    }
    prov_path = release_dir / "acestep-provenance.json"
    prov_path.write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    return prov_path
