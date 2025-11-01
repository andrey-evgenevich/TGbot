import os
from datetime import datetime

import pandas as pd
from sqlalchemy import select

from models import FeedbackMessage, SurveyResponse, async_session_maker


async def export_to_excel() -> str:
    """Экспорт данных в Excel файл"""

    # Словари перевода столбцов
    column_translations = {
        "feedback_messages": {
            "id": "ID",
            "telegram_username": "Имя_пользователя_Telegram",
            "telegram_full_name": "ФИО_из_Telegram",
            "user_full_name": "ФИО_пользователя",
            "phone_number": "Номер_телефона",
            "message_type": "Тип_сообщения",
            "message_text": "Текст_сообщения",
            "submission_date": "Дата_отправки",
            "submission_time": "Время_отправки",
            "created_at": "Дата_создания_записи",
        },
        "survey_responses": {
            "id": "ID",
            "telegram_username": "Имя_пользователя_Telegram",
            "telegram_full_name": "ФИО_из_Telegram",
            "user_full_name": "ФИО_пользователя",
            "phone_number": "Номер_телефона",
            "work_experience": "Стаж_работы",
            "department": "Структурное_подразделение",
            "living_conditions": "Условия_проживания",
            "food_organization": "Организация_питания",
            "amenities_provision": "Обеспеченность_необходимым",
            "team_relationships": "Взаимоотношения_в_коллективе",
            "management_quality": "Качество_управления",
            "salary_satisfaction": "Удовлетворенность_зарплатой",
            "understanding_of_salary": "Понимание_зарплаты",
            "career_growth": "Карьерный_рост",
            "equipment_provision": "Обеспеченность_оборудованием",
            "company_pride": "Гордость_за_компанию",
            "recommendation": "Рекомендация_компании",
            "likes": "Что_нравится",
            "improvements": "Что_улучшить",
            "suggestions": "Предложения_и_комментарии",
            "submission_date": "Дата_отправки",
            "submission_time": "Время_отправки",
            "created_at": "Дата_создания_записи",
        },
    }

    # Создаем папку для экспорта
    export_folder = "exports"
    if not os.path.exists(export_folder):
        os.makedirs(export_folder)

    # Генерируем имя файла
    current_datetime = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"отчет_пск_байс_{current_datetime}.xlsx"
    filepath = os.path.join(export_folder, filename)

    async with async_session_maker() as session:
        # Получаем данные из таблиц
        feedback_result = await session.execute(select(FeedbackMessage))
        feedback_data = feedback_result.scalars().all()

        survey_result = await session.execute(select(SurveyResponse))
        survey_data = survey_result.scalars().all()

        # Преобразуем в DataFrame только если есть данные
        if feedback_data:
            feedback_df = pd.DataFrame(
                [
                    {
                        "id": item.id,
                        "telegram_username": item.telegram_username,
                        "telegram_full_name": item.telegram_full_name,
                        "user_full_name": item.user_full_name,
                        "phone_number": item.phone_number,
                        "message_type": item.message_type,
                        "message_text": item.message_text,
                        "submission_date": item.submission_date,
                        "submission_time": item.submission_time,
                        "created_at": item.created_at,
                    }
                    for item in feedback_data
                ]
            )
            feedback_df = feedback_df.rename(
                columns=column_translations["feedback_messages"]
            )
        else:
            # Создаем пустой DataFrame с правильными столбцами
            feedback_df = pd.DataFrame(
                columns=list(column_translations["feedback_messages"].values())
            )

        if survey_data:
            survey_df = pd.DataFrame(
                [
                    {
                        "id": item.id,
                        "telegram_username": item.telegram_username,
                        "telegram_full_name": item.telegram_full_name,
                        "user_full_name": item.user_full_name,
                        "phone_number": item.phone_number,
                        "work_experience": item.work_experience,
                        "department": item.department,
                        "living_conditions": item.living_conditions,
                        "food_organization": item.food_organization,
                        "amenities_provision": item.amenities_provision,
                        "team_relationships": item.team_relationships,
                        "management_quality": item.management_quality,
                        "salary_satisfaction": item.salary_satisfaction,
                        "understanding_of_salary": item.understanding_of_salary,
                        "career_growth": item.career_growth,
                        "equipment_provision": item.equipment_provision,
                        "company_pride": item.company_pride,
                        "recommendation": item.recommendation,
                        "likes": item.likes,
                        "improvements": item.improvements,
                        "suggestions": item.suggestions,
                        "submission_date": item.submission_date,
                        "submission_time": item.submission_time,
                        "created_at": item.created_at,
                    }
                    for item in survey_data
                ]
            )
            survey_df = survey_df.rename(
                columns=column_translations["survey_responses"]
            )
        else:
            # Создаем пустой DataFrame с правильными столбцами
            survey_df = pd.DataFrame(
                columns=list(column_translations["survey_responses"].values())
            )

        # Сохраняем в Excel
        with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
            feedback_df.to_excel(writer, sheet_name="Обратная_связь", index=False)
            survey_df.to_excel(writer, sheet_name="Опросы", index=False)

    return filepath
