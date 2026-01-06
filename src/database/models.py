from sqlalchemy import Column, Integer, String, BigInteger, ForeignKey, Boolean, Time, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import func
from src.database.base import Base
import datetime

delete_all = "all, delete-orphan"
sub_id = "subjects.id"

class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    chat_id: Mapped[int] = mapped_column(BigInteger)
    message_thread_id: Mapped[int] = mapped_column(Integer, nullable=True)

    is_queue_open: Mapped[bool] = mapped_column(Boolean, default=False)
    remind_before_start: Mapped[bool] = mapped_column(Boolean, default=True)
    
    active_message_id: Mapped[int] = mapped_column(BigInteger, nullable=True)

    queues = relationship("QueueItem", back_populates="subject", cascade=delete_all)
    schedules = relationship("Schedule", back_populates="subject", cascade=delete_all)
    events = relationship("OneTimeEvent", back_populates="subject", cascade=delete_all)

    __table_args__ = (
        UniqueConstraint("chat_id", "message_thread_id", "title", name="uix_chat_thread_title"),
    )

class QueueItem(Base):
    __tablename__ = "queues"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    user_name: Mapped[str] = mapped_column(String(255))
    subject_id: Mapped[int] = mapped_column(ForeignKey(sub_id))
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    subject = relationship("Subject", back_populates="queues")

class Schedule(Base):
    __tablename__ = "schedules"
    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey(sub_id))
    day_of_week: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[datetime.time] = mapped_column(Time)
    end_time: Mapped[datetime.time] = mapped_column(Time)
    subject = relationship("Subject", back_populates="schedules")

class OneTimeEvent(Base):
    __tablename__ = "one_time_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey(sub_id))
    event_date: Mapped[datetime.date] = mapped_column(DateTime) 
    start_time: Mapped[datetime.time] = mapped_column(Time)
    end_time: Mapped[datetime.time] = mapped_column(Time)
    subject = relationship("Subject", back_populates="events")