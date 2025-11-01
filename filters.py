from aiogram.filters import Filter
from aiogram.types import Message
from config import ADMIN_USER_IDS


class IsAdminFilter(Filter):
    """Фильтр для проверки, является ли пользователь админом"""

    async def __call__(self, message: Message) -> bool:
        return message.from_user.id in ADMIN_USER_IDS
