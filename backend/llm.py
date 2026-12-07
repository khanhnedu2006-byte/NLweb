"""OpenAI-compatible FPT Marketplace REST client; credentials remain server-side."""
import asyncio
import json
import httpx
from .config import settings

class ProviderError(Exception):
    pass

# Per-process concurrency only; not a distributed rate limiter.
_semaphore = asyncio.Semaphore(3)

async def complete(messages):
    cfg = settings()
    base = cfg["base"]
    if not cfg["key"]:
        raise ProviderError("Chưa cấu hình FPT_API_KEY.")
    # The endpoint can be configured as base, /v1, or full /chat/completions.
    endpoint = base if base.endswith("/chat/completions") else base + "/chat/completions"
    payload = {"model":cfg["model"], "messages":messages, "temperature":0.1,
               "max_tokens":1000, "stream":False}
    try:
        async with asyncio.timeout(35):
            async with _semaphore:
                async with httpx.AsyncClient(timeout=httpx.Timeout(29, connect=7)) as client:
                    headers = {"Authorization":"Bearer "+cfg["key"], "Content-Type":"application/json"}
                    r = await client.post(endpoint, headers=headers, json=payload)
                    if r.status_code in (404,405) and not base.endswith(("/v1","/chat/completions")):
                        r = await client.post(base+"/v1/chat/completions", headers=headers, json=payload)
                    if r.status_code == 429:
                        raise ProviderError("FPT Cloud đang giới hạn lượt gọi. Hãy thử lại sau.")
                    if r.status_code in (401,403):
                        raise ProviderError("FPT Cloud từ chối xác thực. Hãy kiểm tra API key và quyền model.")
                    if not r.is_success:
                        raise ProviderError(f"FPT Cloud trả lỗi HTTP {r.status_code}. Kiểm tra endpoint và model.")
                    data = r.json()
                    if isinstance(data.get("data"), dict):
                        data = data["data"]
                    content = data["choices"][0]["message"]["content"]
                    if not isinstance(content,str) or not content.strip():
                        raise ValueError("Empty response")
                    return content
    except ProviderError:
        raise
    except (httpx.TimeoutException, TimeoutError):
        raise ProviderError("FPT Cloud phản hồi quá chậm. Hãy thử lại.") from None
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
        raise ProviderError("Không đọc được phản hồi từ FPT Cloud. Kiểm tra cấu hình API.") from None

def parse_object(text):
    # Models sometimes wrap JSON in markdown or commentary.
    start = text.find("{")
    if start < 0:
        raise ValueError("Model did not return JSON")
    obj, _ = json.JSONDecoder().raw_decode(text[start:])
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object")
    return obj
