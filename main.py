import asyncio
import logging
from datetime import datetime

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, FSInputFile, Message

from config import ADMIN_USER_IDS, BOT_TOKEN, SURVEY_QUESTIONS
from export import export_to_excel
from filters import IsAdminFilter
from keyboards import (
    get_contact_choice_keyboard,
    get_feedback_types_keyboard,
    get_main_menu_keyboard,
    get_survey_keyboard,
)
from models import FeedbackMessage, SurveyResponse, async_session_maker, init_db

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Создаем роутер
router = Router()


# Состояния FSM
class FeedbackStates(StatesGroup):
    waiting_for_feedback_text = State()
    waiting_for_full_name = State()
    waiting_for_phone = State()


class SurveyStates(StatesGroup):
    in_progress = State()


# === КОМАНДЫ ===


@router.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    is_admin = message.from_user.id in ADMIN_USER_IDS
    await message.answer(
        "🏢 Добро пожаловать в систему обратной связи ПСК БАЙС!\n\nВыберите действие:",
        reply_markup=get_main_menu_keyboard(is_admin),
    )


# === ГЛАВНОЕ МЕНЮ ===


@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    is_admin = callback.from_user.id in ADMIN_USER_IDS
    await callback.message.edit_text(
        "🏢 Добро пожаловать в систему обратной связи ПСК БАЙС!\n\nВыберите действие:",
        reply_markup=get_main_menu_keyboard(is_admin),
    )
    await callback.answer()


# === ОБРАТНАЯ СВЯЗЬ ===


@router.callback_query(F.data == "feedback")
async def start_feedback(callback: CallbackQuery):
    """Начало процесса обратной связи"""
    await callback.message.edit_text(
        "Выберите тип сообщения:", reply_markup=get_feedback_types_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data.in_(["Похвала", "Жалоба", "Сообщение"]))
async def feedback_type_selected(callback: CallbackQuery, state: FSMContext):
    """Выбор типа обратной связи"""
    feedback_type = callback.data
    await state.update_data(feedback_type=feedback_type)

    if feedback_type == "Похвала":
        message_text = "📝 Напишите ваш текст для 'Похвала':"
    elif feedback_type == "Жалоба":
        message_text = "📝 Напишите ваш текст для 'Жалоба':"
    else:
        message_text = "📝 Напишите ваш текст для 'Сообщение':"

    await callback.message.edit_text(message_text)
    await state.set_state(FeedbackStates.waiting_for_feedback_text)
    await callback.answer()


@router.message(FeedbackStates.waiting_for_feedback_text)
async def feedback_text_received(message: Message, state: FSMContext):
    """Получение текста обратной связи"""
    await state.update_data(feedback_text=message.text)

    await message.answer(
        "Хотите ли вы оставить свои контактные данные для обратной связи?",
        reply_markup=get_contact_choice_keyboard(),
    )


@router.callback_query(F.data == "anonymous")
async def feedback_anonymous(callback: CallbackQuery, state: FSMContext):
    """Анонимная отправка"""
    data = await state.get_data()
    user = callback.from_user

    async with async_session_maker() as session:
        feedback = FeedbackMessage(
            telegram_username=user.username or user.first_name,
            telegram_full_name=f"{user.first_name or ''} {user.last_name or ''}".strip(),
            user_full_name=None,
            phone_number=None,
            message_type=data["feedback_type"],
            message_text=data["feedback_text"],
            submission_date=datetime.now().date(),
            submission_time=datetime.now().time(),
        )
        session.add(feedback)
        await session.commit()

    await callback.message.edit_text(
        "✅ Ваше сообщение успешно отправлено анонимно!\n\n"
        "Для возврата в главное меню используйте /start"
    )
    await state.clear()
    await callback.answer()


@router.callback_query(F.data == "with_contacts")
async def feedback_with_contacts(callback: CallbackQuery, state: FSMContext):
    """Запрос ФИО"""
    await callback.message.edit_text("📋 Введите ваше ФИО (полное имя):")
    await state.set_state(FeedbackStates.waiting_for_full_name)
    await callback.answer()


@router.message(FeedbackStates.waiting_for_full_name)
async def full_name_received(message: Message, state: FSMContext):
    """Получение ФИО"""
    await state.update_data(user_full_name=message.text)
    await message.answer("📞 Теперь введите ваш номер телефона:")
    await state.set_state(FeedbackStates.waiting_for_phone)


@router.message(FeedbackStates.waiting_for_phone)
async def phone_received(message: Message, state: FSMContext):
    """Получение телефона и сохранение"""
    data = await state.get_data()
    user = message.from_user

    async with async_session_maker() as session:
        feedback = FeedbackMessage(
            telegram_username=user.username or user.first_name,
            telegram_full_name=f"{user.first_name or ''} {user.last_name or ''}".strip(),
            user_full_name=data["user_full_name"],
            phone_number=message.text,
            message_type=data["feedback_type"],
            message_text=data["feedback_text"],
            submission_date=datetime.now().date(),
            submission_time=datetime.now().time(),
        )
        session.add(feedback)
        await session.commit()

    feedback_type = data["feedback_type"]
    success_message = "✅ Ваше сообщение успешно сохранено с контактными данными!"

    if feedback_type in ["Жалоба", "Сообщение"]:
        success_message += "\n\nБлагодарим Вас за обратную связь, мы ознакомимся и обязательно примем меры для решения возникшей ситуации/вопроса"

    success_message += "\n\nДля возврата в главное меню используйте /start"

    await message.answer(success_message)
    await state.clear()


# === ОПРОС ===


@router.callback_query(F.data == "survey")
async def start_survey(callback: CallbackQuery, state: FSMContext):
    """Начало опроса"""
    await state.update_data(
        current_question=0,
        survey_answers={},
        question_history=[],  # История пройденных вопросов для корректного "Назад"
    )
    await ask_question(callback.message, state, edit=True)
    await state.set_state(SurveyStates.in_progress)
    await callback.answer()


async def ask_question(message: Message, state: FSMContext, edit: bool = False):
    """Задать вопрос опроса"""
    data = await state.get_data()
    current_question = data["current_question"]
    survey_answers = data.get("survey_answers", {})
    question_history = data.get("question_history", [])

    # Пропуск вопросов
    while current_question < len(SURVEY_QUESTIONS):
        question = SURVEY_QUESTIONS[current_question]

        if (
            question.get("skip_if_office")
            and survey_answers.get("department") == "Офис"
        ):
            current_question += 1
            await state.update_data(current_question=current_question)
            continue

        if (
            question.get("skip_if_anonim")
            and survey_answers.get("anonim") == "Анонимно"
        ):
            current_question += 1
            await state.update_data(current_question=current_question)
            continue

        break

    if current_question >= len(SURVEY_QUESTIONS):
        await finish_survey(message, state)
        return

    question = SURVEY_QUESTIONS[current_question]

    # Проверяем, можно ли вернуться назад (есть ли история)
    show_back = len(question_history) > 0

    if question.get("free_text"):
        text = question["text"]
        if edit:
            await message.edit_text(text)
        else:
            await message.answer(text)
    else:
        keyboard = get_survey_keyboard(question["options"], show_back=show_back)
        if edit:
            await message.edit_text(question["text"], reply_markup=keyboard)
        else:
            await message.answer(question["text"], reply_markup=keyboard)


@router.callback_query(SurveyStates.in_progress, F.data == "back")
async def survey_back(callback: CallbackQuery, state: FSMContext):
    """Назад в опросе"""
    data = await state.get_data()
    question_history = data.get("question_history", [])
    survey_answers = data.get("survey_answers", {})

    if not question_history:
        await callback.answer("Вы уже в начале опроса", show_alert=True)
        return

    # Берем предыдущий вопрос из истории
    previous_question_index = question_history.pop()

    # Удаляем ответ на текущий вопрос
    current_question_id = SURVEY_QUESTIONS[data["current_question"]]["id"]
    if current_question_id in survey_answers:
        del survey_answers[current_question_id]

    # Обновляем состояние
    await state.update_data(
        current_question=previous_question_index,
        question_history=question_history,
        survey_answers=survey_answers,
    )

    await ask_question(callback.message, state, edit=True)
    await callback.answer()


@router.callback_query(SurveyStates.in_progress)
async def survey_answer(callback: CallbackQuery, state: FSMContext):
    """Обработка ответа на опрос"""
    # Игнорируем callback "back" - он обрабатывается отдельно
    if callback.data == "back":
        return

    data = await state.get_data()
    current_question = data["current_question"]
    question = SURVEY_QUESTIONS[current_question]
    question_history = data.get("question_history", [])

    answer_value = callback.data

    # Пытаемся преобразовать в int только если это не текстовый вопрос
    if not question.get("free_text"):
        try:
            answer_value = int(answer_value)
        except (ValueError, TypeError):
            pass

    survey_answers = data.get("survey_answers", {})
    survey_answers[question["id"]] = answer_value

    # Добавляем текущий вопрос в историю
    question_history.append(current_question)

    await state.update_data(
        current_question=current_question + 1,
        survey_answers=survey_answers,
        question_history=question_history,
    )

    await ask_question(callback.message, state, edit=True)
    await callback.answer()


@router.message(SurveyStates.in_progress)
async def survey_text_answer(message: Message, state: FSMContext):
    """Обработка текстового ответа"""
    data = await state.get_data()
    current_question = data["current_question"]
    question = SURVEY_QUESTIONS[current_question]
    question_history = data.get("question_history", [])

    survey_answers = data.get("survey_answers", {})
    survey_answers[question["id"]] = message.text

    # Добавляем текущий вопрос в историю
    question_history.append(current_question)

    await state.update_data(
        current_question=current_question + 1,
        survey_answers=survey_answers,
        question_history=question_history,
    )

    await ask_question(message, state, edit=False)


async def finish_survey(message: Message, state: FSMContext):
    """Завершение опроса"""
    data = await state.get_data()
    answers = data["survey_answers"]
    user = message.from_user if hasattr(message, "from_user") else message.chat

    telegram_username = user.username or user.first_name
    telegram_full_name = f"{user.first_name or ''} {user.last_name or ''}".strip()

    is_anonymous = answers.get("anonim") == "Анонимно"

    if is_anonymous:
        user_full_name = "Анонимно"
        phone_number = "Анонимно"
    else:
        user_full_name = answers.get("name", "")
        phone_number = answers.get("phone", "")

    # Функция для безопасного преобразования в int
    def safe_int(value):
        """Безопасное преобразование в int, возвращает None если невозможно"""
        if value is None:
            return None
        try:
            return int(value)
        except (ValueError, TypeError):
            return None

    # Функция для безопасного преобразования в str
    def safe_str(value):
        """Безопасное преобразование в str, возвращает None если пусто"""
        if value is None:
            return None
        return str(value) if value else None

    async with async_session_maker() as session:
        survey = SurveyResponse(
            telegram_username=telegram_username,
            telegram_full_name=telegram_full_name,
            user_full_name=user_full_name,
            phone_number=phone_number,
            work_experience=safe_str(answers.get("work_experience")),
            department=safe_str(answers.get("department")),
            living_conditions=safe_int(answers.get("living_conditions")),
            food_organization=safe_int(answers.get("food_organization")),
            amenities_provision=safe_int(answers.get("amenities_provision")),
            team_relationships=safe_int(answers.get("team_relationships")),
            management_quality=safe_int(answers.get("management_quality")),
            salary_satisfaction=safe_int(answers.get("salary_satisfaction")),
            understanding_of_salary=safe_int(answers.get("understanding_of_salary")),
            career_growth=safe_int(answers.get("career_growth")),
            equipment_provision=safe_int(answers.get("equipment_provision")),
            company_pride=safe_int(answers.get("company_pride")),
            recommendation=safe_int(answers.get("recommendation")),
            likes=safe_str(answers.get("likes")),
            improvements=safe_str(answers.get("improvements")),
            suggestions=safe_str(answers.get("suggestions")),
            submission_date=datetime.now().date(),
            submission_time=datetime.now().time(),
        )
        session.add(survey)
        await session.commit()

    await message.answer(
        "✅ Благодарим вас за искренние ответы и уделенное время!\n"
        "Ваше мнение будет тщательно проанализировано и учтено для принятия решений по внедрению улучшений.\n\n"
        "Для возврата в главное меню нажмите /start"
    )
    await state.clear()


# === ЭКСПОРТ (только для админов) ===


@router.callback_query(F.data == "export", IsAdminFilter())
async def handle_export(callback: CallbackQuery):
    """Обработка экспорта данных"""
    await callback.answer("⏳ Генерация отчета...", show_alert=True)

    try:
        filepath = await export_to_excel()

        file = FSInputFile(filepath)
        await callback.message.answer_document(
            file, caption="✅ Отчет успешно сгенерирован!"
        )

        await callback.message.edit_text(
            "📥 Файл отправлен!\n\nДля возврата в главное меню используйте /start"
        )
    except Exception as e:
        logger.error(f"Ошибка при экспорте: {e}")
        await callback.message.edit_text(
            "❌ Произошла ошибка при генерации отчета.\n\n"
            "Для возврата в главное меню используйте /start"
        )


async def main():
    """Запуск бота"""
    # Инициализация БД
    await init_db()

    # Создание бота и диспетчера
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    await bot.delete_webhook(drop_pending_updates=True)

    # Регистрация роутера
    dp.include_router(router)

    logger.info("Бот запущен!")

    # Запуск polling
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
