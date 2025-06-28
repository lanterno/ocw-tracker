from typing import List, Optional

import strawberry

from fastapi import FastAPI
from strawberry.fastapi import GraphQLRouter

from services.parser.database import get_db_session
from services.parser.models import Repository, CourseModel, InstructorModel, TopicModel

db_session = get_db_session()


@strawberry.type
class Instructor:
    title: str
    first_name: str
    last_name: str


@strawberry.type
class Topic:
    name: str


@strawberry.type
class Course:
    id: int
    title: str
    course_number: str
    image_src: str
    academic_term: str
    academic_year: str
    level: str
    description: str

    @strawberry.field()
    def image_url(self) -> str:
        return f"https://ocw.mit.edu{self.image_src}"

    @strawberry.field()
    def instructors(self) -> List[Instructor]:
        instructors_repo = Repository(db_session, InstructorModel)
        instructors = instructors_repo.query_.filter(
            InstructorModel.courses.any(id=self.id)
        )
        return [
            Instructor(**instructor.to_dict(exclude_id=True))
            for instructor in instructors
        ]

    @strawberry.field()
    def topics(self) -> List[Topic]:
        topics_repo = Repository(db_session, TopicModel)
        topics = topics_repo.query_.filter(TopicModel.courses.any(id=self.id))
        return [Topic(**topic.to_dict(exclude_id=True)) for topic in topics]


@strawberry.type
class Query:
    @strawberry.field()
    def courses(
        self, level: Optional[str] = None, topic_name: Optional[str] = None
    ) -> List[Course]:
        courses_repo = Repository(session=db_session, model=CourseModel)
        query = courses_repo.query_
        if level:
            query = query.filter_by(level=level)
        if topic_name:
            query = query.filter(CourseModel.topics.any(name=topic_name))

        return [Course(**course.to_dict()) for course in query.all()]


schema = strawberry.Schema(Query)

graphql_app = GraphQLRouter(schema)

app = FastAPI()
app.include_router(graphql_app, prefix="/graph")
