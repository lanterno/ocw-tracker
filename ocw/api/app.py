from typing import List, Optional

import strawberry

from fastapi import FastAPI
from strawberry.fastapi import GraphQLRouter

from ocw.parser.database import get_db_session
from ocw.parser.models import Repository, CourseModel, InstructorModel, TopicModel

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
    title: str
    course_number: str
    academic_term: str
    academic_year: str
    level: str
    description: str

    @strawberry.field()
    def instructors(self) -> List[Instructor]:
        instructors_repo = Repository(session=db_session, model=InstructorModel)
        instructors = []
        for instructor in instructors_repo.query().all():
            instructors.append(
                Instructor(**instructor.to_dict(exclude_id=True))
            )

        return instructors

    @strawberry.field()
    def topics(self) -> List[Topic]:
        topics_repo = Repository(session=db_session, model=TopicModel)
        topics = []
        for topic in topics_repo.query().all():
            topics.append(
                Topic(**topic.to_dict(exclude_id=True))
            )

        return topics


@strawberry.type
class Query:
    @strawberry.field()
    def courses(self, level: Optional[str] = None) -> List[Course]:
        courses_repo = Repository(session=db_session, model=CourseModel)
        courses = []
        filters = {}
        if level:
            filters["level"] = level
        for course in courses_repo.query(**filters).all():
            courses.append(
                Course(**course.to_dict(exclude_id=True))
            )

        return courses


schema = strawberry.Schema(Query)

graphql_app = GraphQLRouter(schema)

app = FastAPI()
app.include_router(graphql_app, prefix="/graph")
