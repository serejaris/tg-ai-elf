from collections import defaultdict

from config import settings


class HistoryService:
    def __init__(self):
        self._histories: dict[int, list[dict]] = defaultdict(list)

    def add_message(self, chat_id: int, role: str, content: str) -> None:
        self._histories[chat_id].append({"role": role, "content": content})
        self._trim(chat_id)

    def get_messages(self, chat_id: int) -> list[dict]:
        return self._histories[chat_id].copy()

    def clear(self, chat_id: int) -> None:
        self._histories[chat_id] = []

    def remove_last(self, chat_id: int) -> None:
        if self._histories[chat_id]:
            self._histories[chat_id].pop()

    def _trim(self, chat_id: int) -> None:
        max_messages = settings.max_history * 2
        self._histories[chat_id] = self._histories[chat_id][-max_messages:]


history_service = HistoryService()
