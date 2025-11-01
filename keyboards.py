from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_main_menu_keyboard(is_admin: bool = False) -> InlineKeyboardMarkup:
    """Главное меню"""
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 Пройти опрос", callback_data="survey")
    builder.button(text="💬 Оставить сообщение", callback_data="feedback")

    if is_admin:
        builder.button(text="📥 Экспорт данных", callback_data="export")

    builder.adjust(1)
    return builder.as_markup()


def get_feedback_types_keyboard() -> InlineKeyboardMarkup:
    """Типы обратной связи"""
    builder = InlineKeyboardBuilder()
    builder.button(text="👍 Похвала", callback_data="Похвала")
    builder.button(text="👎 Жалоба", callback_data="Жалоба")
    builder.button(text="💭 Сообщение", callback_data="Сообщение")
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    builder.adjust(1)
    return builder.as_markup()


def get_contact_choice_keyboard() -> InlineKeyboardMarkup:
    """Выбор оставления контактов"""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да, оставить контакты", callback_data="with_contacts")
    builder.button(text="❌ Нет, отправить анонимно", callback_data="anonymous")
    builder.adjust(1)
    return builder.as_markup()


def get_survey_keyboard(options: list, show_back: bool = False) -> InlineKeyboardMarkup:
    """Клавиатура для опроса"""
    builder = InlineKeyboardBuilder()

    for option_text, option_value in options:
        builder.button(text=option_text, callback_data=str(option_value))

    if show_back:
        builder.button(text="🔙 Назад", callback_data="back")

    builder.adjust(1)
    return builder.as_markup()
