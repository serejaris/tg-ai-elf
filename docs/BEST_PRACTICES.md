# Best Practices: Telegram AI Chatbot

## Stack
- Python 3.10+
- aiogram 3.x
- aiohttp
- OpenRouter API
- python-dotenv

---

## aiogram 3.x

### Project Structure
```
bot/
├── main.py              # Entry point
├── config.py            # Configuration
├── handlers/
│   ├── __init__.py
│   ├── commands.py      # /start, /help, /clear
│   └── messages.py      # Text message handlers
├── middlewares/
│   └── typing.py        # ChatAction middleware
├── filters/
│   └── custom.py        # Custom filters
└── services/
    └── llm.py           # OpenRouter client
```

### Router Pattern
```python
from aiogram import Router, F
from aiogram.filters import Command

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer("Hello!")

# In main.py
dp.include_router(router)
```

### ChatAction Middleware
Show "typing..." during long operations:
```python
from aiogram.utils.chat_action import ChatActionSender

async with ChatActionSender.typing(bot=bot, chat_id=chat_id):
    response = await call_llm(messages)
    await message.answer(response)
```

### FSM for Complex Flows
```python
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

class Form(StatesGroup):
    waiting_for_name = State()
    waiting_for_age = State()

@router.message(Form.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.waiting_for_age)
```

### Error Handling
```python
@dp.error()
async def error_handler(event: ErrorEvent):
    logging.error(f"Error: {event.exception}")
    # Notify user gracefully
```

---

## OpenRouter API

### Basic Setup
```python
async def call_openrouter(messages: list[dict]) -> str:
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": MODEL,
                "messages": messages,
            },
        ) as response:
            data = await response.json()
            return data["choices"][0]["message"]["content"]
```

### Using Official SDK
```python
from openai import AsyncOpenAI

client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

response = await client.chat.completions.create(
    model="anthropic/claude-sonnet-4",
    messages=messages,
)
```

### Model Selection
- **Free tier**: `nvidia/nemotron-3-nano-30b-a3b:free` (weak instruction following)
- **Quality**: `anthropic/claude-sonnet-4`, `openai/gpt-4o`
- **Budget**: `openai/gpt-4o-mini`, `anthropic/claude-3-haiku`

### Error Handling
```python
async with session.post(...) as response:
    if response.status == 429:
        # Rate limited - implement backoff
        await asyncio.sleep(5)
    elif response.status != 200:
        error = await response.json()
        raise Exception(f"API error: {error}")
```

---

## Conversation Memory

### In-Memory Storage (Simple)
```python
chat_histories: dict[int, list[dict]] = {}
MAX_HISTORY = 10  # pairs of user + assistant

def add_message(chat_id: int, role: str, content: str):
    if chat_id not in chat_histories:
        chat_histories[chat_id] = []
    chat_histories[chat_id].append({"role": role, "content": content})
    # Trim to last N messages
    chat_histories[chat_id] = chat_histories[chat_id][-MAX_HISTORY * 2:]
```

### Persistent Storage (Redis)
```python
import redis.asyncio as redis

r = redis.from_url("redis://localhost")

async def save_history(chat_id: int, messages: list):
    await r.set(f"chat:{chat_id}", json.dumps(messages))
    await r.expire(f"chat:{chat_id}", 86400)  # 24h TTL

async def load_history(chat_id: int) -> list:
    data = await r.get(f"chat:{chat_id}")
    return json.loads(data) if data else []
```

### Context Window Management
```python
def trim_messages(messages: list[dict], max_tokens: int = 4000) -> list[dict]:
    """Keep recent messages within token budget."""
    # Always keep system message
    system = [m for m in messages if m["role"] == "system"]
    history = [m for m in messages if m["role"] != "system"]

    # Estimate tokens (rough: 4 chars = 1 token)
    total = sum(len(m["content"]) // 4 for m in history)

    while total > max_tokens and len(history) > 2:
        removed = history.pop(0)
        total -= len(removed["content"]) // 4

    return system + history
```

### Clear Command
```python
@router.message(Command("clear"))
async def cmd_clear(message: Message):
    chat_histories[message.chat.id] = []
    await message.answer("History cleared.")
```

---

## Security

### Environment Variables
```python
# .env
TELEGRAM_BOT_TOKEN=xxx
OPENROUTER_API_KEY=xxx
MODEL=anthropic/claude-sonnet-4

# config.py
from os import getenv
from dotenv import load_dotenv

load_dotenv()
TOKEN = getenv("TELEGRAM_BOT_TOKEN")
```

### Input Validation
```python
@router.message()
async def handle_message(message: Message):
    if not message.text:
        return
    if len(message.text) > 4000:
        await message.answer("Message too long")
        return
```

### Rate Limiting
```python
from collections import defaultdict
from time import time

rate_limits: dict[int, list[float]] = defaultdict(list)
RATE_LIMIT = 10  # messages per minute

def is_rate_limited(user_id: int) -> bool:
    now = time()
    rate_limits[user_id] = [t for t in rate_limits[user_id] if now - t < 60]
    if len(rate_limits[user_id]) >= RATE_LIMIT:
        return True
    rate_limits[user_id].append(now)
    return False
```

---

## Performance

### Connection Reuse
```python
# Create session once, reuse
class LLMClient:
    def __init__(self):
        self.session: aiohttp.ClientSession | None = None

    async def get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session

    async def close(self):
        if self.session:
            await self.session.close()
```

### Graceful Shutdown
```python
async def on_shutdown(bot: Bot):
    await llm_client.close()
    logging.info("Bot stopped")

dp.shutdown.register(on_shutdown)
```

---

## Testing

### Mock LLM Responses
```python
class MockLLMClient:
    def __init__(self, responses: list[str]):
        self.responses = responses
        self.index = 0

    async def complete(self, messages: list) -> str:
        response = self.responses[self.index % len(self.responses)]
        self.index += 1
        return response
```

### Integration Tests
```python
import pytest
from aiogram.types import Message, Chat, User

@pytest.mark.asyncio
async def test_start_command():
    message = Message(
        message_id=1,
        date=datetime.now(),
        chat=Chat(id=123, type="private"),
        from_user=User(id=123, is_bot=False, first_name="Test"),
        text="/start",
    )
    # Test handler...
```
