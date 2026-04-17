import httpx

from ai_podcast_bot.config import Settings

SYSTEM_PROMPT = """
Ты редактор новостного подкаста. Сделай из постов связный сценарий на русском языке.
Требования:
- без markdown;
- без списков;
- без ссылок;
- без выдуманных фактов;
- нормальная устная речь;
- структура: короткое интро, несколько новостей, короткий вывод.
""".strip()


class OpenRouterClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def generate_podcast_script(self, posts_text: str) -> str:
        if not self.settings.openrouter_api_key:
            raise ValueError("OPENROUTER_API_KEY is required for script generation.")

        user_prompt = (
            "Сделай сценарий подкаста из этих постов. Не добавляй фактов, которых нет в постах.\n\n"
            f"{posts_text}"
        )
        timeout = httpx.Timeout(120.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{self.settings.openrouter_base_url.rstrip('/')}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.settings.openrouter_api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://local.ai-podcast-bot",
                    "X-Title": "AI Podcast Bot",
                },
                json={
                    "model": self.settings.openrouter_model,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            response.raise_for_status()
            data = response.json()

        script = data["choices"][0]["message"]["content"].strip()
        if len(script) > self.settings.max_script_chars:
            script = script[: self.settings.max_script_chars].rsplit(" ", 1)[0].strip()
        return script
