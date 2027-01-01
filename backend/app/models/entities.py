from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"
    username: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]


class Token(Base):
    __tablename__ = "tokens"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    digest: Mapped[str] = mapped_column(unique=True)
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Experiment(Base):
    __tablename__ = "experiments"
    owner: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    config: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(default="created")
    total: Mapped[int]
    done: Mapped[int] = mapped_column(default=0)
    report: Mapped[dict | None] = mapped_column(JSONB)

    @property
    def usage(self) -> dict[str, int] | None:
        if not self.config.get("live") or not self.report:
            return None
        data = self.report.get("partial") or self.report["metrics"]
        return {key: data[key] for key in ("requests", "reported_tokens")}

    __table_args__ = (
        Index("history", "owner", "created_at"),
        CheckConstraint("status in ('created','queued','running','completed','failed','cancelled')"),
        CheckConstraint("total between 1 and 26 and done between 0 and total"),
    )


class Case(Base):
    __tablename__ = "cases"
    experiment_id: Mapped[UUID] = mapped_column(ForeignKey("experiments.id"))
    scenario: Mapped[str]
    result: Mapped[dict] = mapped_column(JSONB)
    trace: Mapped[dict] = mapped_column(JSONB)
    __table_args__ = (UniqueConstraint("experiment_id", "scenario"),)


class Event(Base):
    __tablename__ = "events"
    experiment_id: Mapped[UUID] = mapped_column(ForeignKey("experiments.id"))
    sequence: Mapped[int]
    status: Mapped[str]
    done: Mapped[int]
    total: Mapped[int]
    scenario: Mapped[str | None]
    verdict: Mapped[str | None]
    __table_args__ = (UniqueConstraint("experiment_id", "sequence"),)
