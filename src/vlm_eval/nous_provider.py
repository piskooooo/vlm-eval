"""Nous Portal Chat Completions with a dedicated key and fixed origin."""

import base64
import json
import math
import os
import urllib.error
import urllib.request
from http.client import HTTPException

from .dataset import parse_json, text
from .openai_provider import (
    MAX_REQUEST_BYTES,
    MAX_RESPONSE_BYTES,
    OpenAIConfigurationError,
    OpenAIRequestError,
    OpenAIResponseError,
    output_schema,
)
from .providers import NoRedirect

ENDPOINT = "https://inference-api.nousresearch.com/v1/chat/completions"


def record(raw):
    if not isinstance(raw, dict) or raw.get("error") is not None:
        raise OpenAIRequestError("upstream_error")
    result = {
        k: raw[k] for k in ("model", "id", "provider") if isinstance(raw.get(k), str)
    }
    usage = raw.get("usage")
    counts = {}
    if isinstance(usage, dict):
        for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
            if type(usage.get(key)) is int and usage[key] >= 0:
                counts[key] = usage[key]
        for parent, key in [
            ("prompt_tokens_details", "cached_tokens"),
            ("completion_tokens_details", "reasoning_tokens"),
        ]:
            detail = usage.get(parent)
            if (
                isinstance(detail, dict)
                and type(detail.get(key)) is int
                and detail[key] >= 0
            ):
                counts[key] = detail[key]
    result["usage"] = counts
    choices = raw.get("choices")
    if (
        not isinstance(choices, list)
        or len(choices) != 1
        or not isinstance(choices[0], dict)
    ):
        return result
    choice = choices[0]
    msg = choice.get("message")
    if (
        not isinstance(msg, dict)
        or msg.get("role") != "assistant"
        or choice.get("error") is not None
    ):
        return result
    result["completed"] = choice.get("finish_reason") == "stop"
    result["refused"] = bool(msg.get("refusal"))
    if isinstance(msg.get("content"), str):
        result["content"] = msg["content"]
    return result


class Nous:
    def __init__(
        self,
        model,
        *,
        api_key=None,
        temperature=None,
        seed=None,
        max_tokens=512,
        timeout=120.0,
    ):
        if temperature is not None or seed is not None:
            raise OpenAIConfigurationError(
                "Nous uses provider sampling defaults. Omit --temperature and --seed."
            )
        key = os.environ.get("NOUS_API_KEY") if api_key is None else api_key
        if (
            not isinstance(key, str)
            or not key
            or any(not 33 <= ord(c) <= 126 for c in key)
        ):
            raise OpenAIConfigurationError(
                "Set a dedicated NOUS_API_KEY without whitespace."
            )
        if (
            not text(model)
            or type(max_tokens) is not int
            or max_tokens <= 0
            or not math.isfinite(timeout)
            or timeout <= 0
        ):
            raise OpenAIConfigurationError("Invalid Nous model or limits.")
        self._key = key
        self.timeout = timeout
        self.metadata = {
            "interface": "nous-chat",
            "model": model,
            "settings": {"max_tokens": max_tokens, "sampling": "model_default"},
            "format": "strict-json-schema-string-or-null-v1",
            "timeout_seconds": timeout,
            "retries": 0,
            "stream": False,
            "endpoint_recorded": False,
        }

    def generate(self, prompt, images, *, fields):
        content = [{"type": "text", "text": prompt}]
        for image in images:
            data = image["bytes"]
            mime = "image/png" if data.startswith(b"\x89PNG") else "image/jpeg"
            url = f"data:{mime};base64," + base64.b64encode(data).decode("ascii")
            content.append({"type": "image_url", "image_url": {"url": url}})
        body = json.dumps(
            {
                "model": self.metadata["model"],
                "stream": False,
                "max_tokens": self.metadata["settings"]["max_tokens"],
                "messages": [{"role": "user", "content": content}],
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "vision_evaluation",
                        "strict": True,
                        "schema": output_schema(fields),
                    },
                },
            },
            allow_nan=False,
        ).encode()
        if len(body) > MAX_REQUEST_BYTES:
            raise OpenAIRequestError("request_too_large")
        request = urllib.request.Request(
            ENDPOINT,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self._key,
            },
        )
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), NoRedirect()
        )
        try:
            with opener.open(request, timeout=self.timeout) as response:
                data = response.read(MAX_RESPONSE_BYTES + 1)
        except urllib.error.HTTPError as exc:
            code = {
                401: "authentication_error",
                403: "authentication_error",
                429: "rate_limited",
            }.get(exc.code, "http_error")
            exc.close()
            raise OpenAIRequestError(code) from None
        except (OSError, HTTPException, ValueError):
            raise OpenAIRequestError("transport_error") from None
        if len(data) > MAX_RESPONSE_BYTES:
            raise OpenAIRequestError("response_too_large")
        try:
            safe = record(parse_json(data))
            if any(self._key in v for v in safe.values() if isinstance(v, str)):
                raise OpenAIRequestError("credential_echo")
            return safe
        except (ValueError, RecursionError):
            raise OpenAIRequestError("invalid_response_json") from None

    def parse_response(self, raw, fields):
        if raw.get("refused"):
            raise OpenAIResponseError("refusal")
        if not raw.get("completed"):
            raise OpenAIResponseError("incomplete")
        try:
            answer = parse_json(raw.get("content", ""))
        except (ValueError, RecursionError):
            raise OpenAIResponseError("malformed_output") from None
        if (
            not isinstance(answer, dict)
            or set(answer) != set(fields)
            or any(
                v is not None and (not isinstance(v, str) or self._key in v)
                for v in answer.values()
            )
        ):
            raise OpenAIResponseError("malformed_output")
        return answer
