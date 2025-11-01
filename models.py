import os
from datetime import datetime

from dotenv import load_dotenv
from sqlalchemy import Date, DateTime, Integer, String, Text, Time, func
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

load_dotenv()

# Создаем URL для подключения к БД
DATABASE_URL = f"postgresql+asyncpg://{os.getenv('DB_USER', 'postgres')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_NAME', 'database')}"

# Создаем асинхронный движок
engine = create_async_engine(DATABASE_URL + "?async_fallback=True", echo=False)
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


class Base(AsyncAttrs, DeclarativeBase):
    """Базовый класс для всех моделей"""

    pass


class SurveyResponse(Base):
    __tablename__ = "survey_responses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_username: Mapped[str] = mapped_column(String(100), nullable=False)
    telegram_full_name: Mapped[str | None] = mapped_column(String(200))
    user_full_name: Mapped[str | None] = mapped_column(String(200))
    phone_number: Mapped[str | None] = mapped_column(String(50))
    work_experience: Mapped[str | None] = mapped_column(String(50))
    department: Mapped[str | None] = mapped_column(String(100))
    living_conditions: Mapped[int | None] = mapped_column(Integer)
    food_organization: Mapped[int | None] = mapped_column(Integer)
    amenities_provision: Mapped[int | None] = mapped_column(Integer)
    team_relationships: Mapped[int | None] = mapped_column(Integer)
    management_quality: Mapped[int | None] = mapped_column(Integer)
    salary_satisfaction: Mapped[int | None] = mapped_column(Integer)
    understanding_of_salary: Mapped[int | None] = mapped_column(Integer)
    career_growth: Mapped[int | None] = mapped_column(Integer)
    equipment_provision: Mapped[int | None] = mapped_column(Integer)
    company_pride: Mapped[int | None] = mapped_column(Integer)
    recommendation: Mapped[int | None] = mapped_column(Integer)
    likes: Mapped[str | None] = mapped_column(Text)
    improvements: Mapped[str | None] = mapped_column(Text)
    suggestions: Mapped[str | None] = mapped_column(Text)
    submission_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    submission_time: Mapped[datetime] = mapped_column(Time, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class FeedbackMessage(Base):
    __tablename__ = "feedback_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_username: Mapped[str] = mapped_column(String(100), nullable=False)
    telegram_full_name: Mapped[str | None] = mapped_column(String(200))
    user_full_name: Mapped[str | None] = mapped_column(String(200))
    phone_number: Mapped[str | None] = mapped_column(String(50))
    message_type: Mapped[str] = mapped_column(String(50), nullable=False)
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    submission_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    submission_time: Mapped[datetime] = mapped_column(Time, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


async def init_db():
    """Создание всех таблиц"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
