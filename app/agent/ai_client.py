import json
import time
import requests
from app.config import AppConfig


class AIClient:
    """OpenAI-compatible chat API client with web_search support."""

    def __init__(self):
        self.api_key = AppConfig.ai_api_key()
        self.base_url = AppConfig.ai_base_url()
        self.model = AppConfig.ai_model()

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def chat(self, messages, enable_web_search=False, temperature=0.7, max_tokens=4096, timeout=300, max_retries=3):
        """
        Send a chat completion request.

        Args:
            messages: List of message dicts [{"role": "system"|"user"|"assistant", "content": "..."}]
            enable_web_search: If True, enable web search tool
            temperature: Sampling temperature
            max_tokens: Max tokens in response
            timeout: Request timeout in seconds (default 300)
            max_retries: Max retry attempts on timeout/network errors (default 3)

        Returns:
            dict with keys: content (str), search_results (list|None)
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if enable_web_search:
            payload["enable_search"] = True
            payload["search_options"] = {
                "forced_search": True,
            }

        url = f"{self.base_url}/chat/completions"

        last_error = None
        for attempt in range(max_retries):
            try:
                resp = requests.post(url, headers=self._headers(), json=payload, timeout=timeout)
                resp.raise_for_status()
                data = resp.json()
                break
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
                last_error = e
                if attempt < max_retries - 1:
                    wait = (attempt + 1) * 10
                    print(f"[AIClient] Request failed (attempt {attempt+1}/{max_retries}): {e}. Retrying in {wait}s...")
                    time.sleep(wait)
                else:
                    raise last_error

        choice = data["choices"][0]
        message = choice["message"]
        content = message.get("content", "")
        reasoning_content = message.get("reasoning_content", "")

        # Extract usage info
        usage = data.get("usage", {})

        # Extract web search results from DashScope response
        # DashScope puts real search results in search_info.web_pages
        web_search_sources = []
        search_info = data.get("search_info", {})
        if not search_info:
            search_info = data.get("search_results", {})
        web_pages = search_info.get("web_pages", []) if isinstance(search_info, dict) else []
        for wp in web_pages:
            web_search_sources.append({
                "title": wp.get("title", ""),
                "url": wp.get("url", wp.get("link", "")),
                "summary": wp.get("snippet", wp.get("content", "")),
            })
        # Also check top-level search_results list format
        if not web_search_sources and isinstance(data.get("search_results"), list):
            for sr in data["search_results"]:
                if isinstance(sr, dict):
                    web_search_sources.append({
                        "title": sr.get("title", ""),
                        "url": sr.get("url", sr.get("link", "")),
                        "summary": sr.get("snippet", sr.get("content", "")),
                    })

        return {
            "content": content,
            "web_search_sources": web_search_sources,
            "raw": data,
            "messages": messages,
            "reasoning_content": reasoning_content,
            "usage": {
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            },
        }

    def chat_search_native(self, messages, temperature=0.3, max_tokens=8192, timeout=300):
        """
        Call DashScope native API (not OpenAI-compatible) to get real search result URLs.
        The native API returns search_info with actual web_pages containing real URLs.
        """
        # Convert base_url from OpenAI-compatible to native endpoint
        native_url = self.base_url.replace(
            "/compatible-mode/v1",
            "/api/v1/services/aigc/text-generation/generation"
        )
        # Fallback: if replace didn't work, try building from scratch
        if native_url == self.base_url:
            native_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"

        print(f"[NativeAPI] URL: {native_url}")
        print(f"[NativeAPI] Model: {self.model}")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "input": {
                "messages": messages,
            },
            "parameters": {
                "temperature": temperature,
                "max_tokens": max_tokens,
                "result_format": "message",
                "enable_search": True,
                "search_options": {
                    "forced_search": True,
                },
            }
        }

        try:
            resp = requests.post(native_url, headers=headers, json=payload, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()
        except requests.exceptions.HTTPError as e:
            print(f"[NativeAPI] HTTP error {resp.status_code}: {resp.text[:500]}")
            return None
        except Exception as e:
            print(f"[NativeAPI] Error: {e}")
            return None

        # Debug: log response structure
        print(f"[NativeAPI] Response keys: {list(data.keys())}")
        output = data.get("output", {})
        print(f"[NativeAPI] Output keys: {list(output.keys()) if isinstance(output, dict) else type(output)}")

        # Extract content from native response format
        choices = output.get("choices", [])
        if not choices:
            print(f"[NativeAPI] No choices in response, output={str(output)[:300]}")
            return None

        message = choices[0].get("message", {})
        content = message.get("content", "")
        reasoning_content = message.get("reasoning_content", "")
        usage = data.get("usage", {})

        # Extract real search results from search_info
        web_search_sources = []
        search_info = output.get("search_info", {})
        if not search_info:
            search_info = data.get("search_info", {})

        # Debug: log search_info
        search_keys = [k for k in (output.keys() if isinstance(output, dict) else []) if "search" in k.lower()]
        print(f"[NativeAPI] search_info keys in output: {search_keys}")
        if search_info:
            print(f"[NativeAPI] search_info type={type(search_info).__name__}, preview={str(search_info)[:300]}")
        else:
            print(f"[NativeAPI] No search_info found in response")

        web_pages = search_info.get("web_pages", []) if isinstance(search_info, dict) else []
        for wp in web_pages:
            web_search_sources.append({
                "title": wp.get("title", ""),
                "url": wp.get("url", wp.get("link", "")),
                "summary": wp.get("snippet", wp.get("content", "")),
            })

        print(f"[NativeAPI] Extracted {len(web_search_sources)} real search results")

        return {
            "content": content,
            "web_search_sources": web_search_sources,
            "raw": data,
            "messages": messages,
            "reasoning_content": reasoning_content,
            "usage": {
                "prompt_tokens": usage.get("input_tokens", usage.get("prompt_tokens", 0)),
                "completion_tokens": usage.get("output_tokens", usage.get("completion_tokens", 0)),
                "total_tokens": usage.get("total_tokens", 0),
            },
        }

    def chat_json(self, messages, enable_web_search=False, temperature=0.3, max_tokens=4096):
        """
        Chat and parse response as JSON. Adds instruction to return JSON.
        """
        system_msg = {
            "role": "system",
            "content": "你是一个专业的网络安全威胁狩猎分析师。请始终以JSON格式返回结果，不要包含markdown代码块标记。",
        }
        all_messages = [system_msg] + messages

        result = self.chat(
            all_messages,
            enable_web_search=enable_web_search,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        content = result["content"].strip()
        # Remove markdown code block wrappers
        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            # Try to extract JSON from the response
            start = content.find("{")
            end = content.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    parsed = json.loads(content[start:end])
                except json.JSONDecodeError:
                    parsed = {"raw_text": content, "parse_error": True}
            elif content.find("[") >= 0:
                start = content.find("[")
                end = content.rfind("]") + 1
                try:
                    parsed = json.loads(content[start:end])
                except json.JSONDecodeError:
                    parsed = {"raw_text": content, "parse_error": True}
            else:
                parsed = {"raw_text": content, "parse_error": True}

        return {
            "data": parsed,
            "web_search_sources": result.get("web_search_sources", []),
            "raw": result["raw"],
            "messages": result["messages"],
            "reasoning_content": result.get("reasoning_content", ""),
            "usage": result.get("usage", {}),
        }
