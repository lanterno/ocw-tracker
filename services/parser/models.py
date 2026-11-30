from typing import Type, Optional, List

from sqlalchemy import Column, String, Table, Text
from sqlalchemy.orm import Session
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from .database import Base


CourseInstructorM2M = Table(
    "course_instructor_m2m",
    Base.metadata,
    Column("course_id", ForeignKey("courses.id")),
    Column("instructor_id", ForeignKey("instructors.id")),
)


CourseTopicM2M = Table(
    "course_topic_m2m",
    Base.metadata,
    Column("course_id", ForeignKey("courses.id")),
    Column("topic_id", ForeignKey("topics.id")),
)


class InstructorModel(Base):
    __tablename__ = "instructors"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(30))
    first_name: Mapped[str] = mapped_column(String(50))
    last_name: Mapped[str] = mapped_column(String(30))
    courses: Mapped[List["CourseModel"]] = relationship(
        secondary=CourseInstructorM2M, back_populates="instructors"
    )


class TopicModel(Base):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    courses: Mapped[List["CourseModel"]] = relationship(
        secondary=CourseTopicM2M, back_populates="topics"
    )


class CourseModel(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[Optional[str]] = mapped_column(String(300))
    url: Mapped[Optional[str]] = mapped_column(String(300))
    course_number: Mapped[Optional[str]] = mapped_column(String(150))
    academic_term: Mapped[Optional[str]] = mapped_column(String(150))
    academic_year: Mapped[Optional[str]] = mapped_column(String(150))
    level: Mapped[Optional[str]] = mapped_column(String(150))
    # Text: OCW descriptions run to thousands of characters; String(150)
    # refused nearly every course, so the catalogue never filled.
    description: Mapped[Optional[str]] = mapped_column(Text)
    image_src: Mapped[Optional[str]] = mapped_column(String(300))
    start_date: Mapped[Optional[str]] = mapped_column(String(90))
    end_date: Mapped[Optional[str]] = mapped_column(String(90))
    instructors: Mapped[List["InstructorModel"]] = relationship(
        secondary=CourseInstructorM2M, back_populates="courses"
    )
    topics: Mapped[List["TopicModel"]] = relationship(
        secondary=CourseTopicM2M, back_populates="courses"
    )


class Repository:
    def __init__(self, session: Session, model: Type[Base]):
        self.session = session
        self.model = model
        self.query_ = self.session.query(self.model)

    def query(self, skip=0, limit=100, **filters):
        filters = filters or {}
        query = self.query_.filter_by(**filters)
        return query.offset(skip).limit(limit)

    def all(self):
        return self.query().all()

    def get(self, **filters):
        return self.query_.filter_by(**filters).one_or_none()

    def create(self, **data):
        instance = self.model(**data)
        self.session.add(instance)
        self.session.commit()
        self.session.refresh(instance)
        return instance

    def get_or_create(self, **data):
        if instance := self.query_.filter_by(**data).one_or_none():
            return instance
        return self.create(**data)
