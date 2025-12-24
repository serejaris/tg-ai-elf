import logging
from openai import AsyncOpenAI

from config import settings

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self):
        self.client = AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=settings.openrouter_api_key,
        )

    async def complete(self, messages: list[dict]) -> str:
        full_messages = [
            {"role": "system", "content": settings.system_prompt}
        ] + messages

        response = await self.client.chat.completions.create(
            model=settings.model,
            messages=full_messages,
        )
        return response.choices[0].message.content

    async def close(self):
        await self.client.close()


llm_service = LLMService()
