import os
from datetime import datetime, timezone
from sqlalchemy import create_engine, event, CheckConstraint, Column, Index, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_URL = os.environ.get("BOOKER_DATABASE_URL", "sqlite:///./booker.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

STATUS_NAMES = ["reading", "plan", "completed", "dropped", "hold"]


@event.listens_for(engine, "connect")
def _enable_foreign_keys(conn, _record):
    conn.execute("PRAGMA foreign_keys=ON")


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    # data-url images, resized client-side
    avatar = Column(Text, nullable=True)
    banner = Column(Text, nullable=True)

    entries = relationship("UserBook", back_populates="user", cascade="all, delete-orphan")


class Author(Base):
    __tablename__ = "authors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)

    books = relationship("Book", back_populates="author")


class Status(Base):
    __tablename__ = "statuses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    cover = Column(String, default="")
    work_id = Column(String, nullable=True, unique=True, index=True)
    author_id = Column(Integer, ForeignKey("authors.id"), nullable=False)

    author = relationship("Author", back_populates="books")
    entries = relationship("UserBook", back_populates="book")


class UserBook(Base):
    __tablename__ = "user_books"
    __table_args__ = (
        Index("ix_user_books_user_book", "user_id", "book_id", unique=True),
        CheckConstraint("rating IS NULL OR (rating >= 0 AND rating <= 5)"),
        CheckConstraint("progress IS NULL OR progress >= 0"),
        CheckConstraint("total_pages IS NULL OR total_pages > 0"),
        CheckConstraint("progress IS NULL OR total_pages IS NULL OR progress <= total_pages"),
        CheckConstraint("rereads >= 0"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"), index=True, nullable=False)
    status_id = Column(Integer, ForeignKey("statuses.id"), nullable=False)
    rating = Column(Float, nullable=True)
    progress = Column(Integer, nullable=True)
    total_pages = Column(Integer, nullable=True)
    rereads = Column(Integer, default=0, nullable=False)
    note = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="entries")
    book = relationship("Book", back_populates="entries")
    status = relationship("Status")


def seed_statuses():
    db = SessionLocal()
    try:
        if db.query(Status).count() == 0:
            for name in STATUS_NAMES:
                db.add(Status(name=name))
            db.commit()
    finally:
        db.close()


Base.metadata.create_all(bind=engine)
seed_statuses()
