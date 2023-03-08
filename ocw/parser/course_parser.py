import logging
from .models import CourseModel, InstructorModel, TopicModel, Repository

logging.basicConfig(level=logging.INFO, handlers=[logging.StreamHandler()])
logger = logging.getLogger(__name__)


def parse_instructor(session, instructor):
    title = instructor.split(" ")[0]
    last_name = instructor.split(" ")[-1]
    first_name = instructor.removeprefix(title).removesuffix(last_name).rstrip().lstrip()

    instructors_repo = Repository(session=session, model=InstructorModel)
    return instructors_repo.get_or_create(
        title=title.replace(".", ""),
        first_name=first_name,
        last_name=last_name
    )


def parse_topic(session, topic):
    topics_repo = Repository(session=session, model=TopicModel)
    return topics_repo.get_or_create(name=topic)


def _parse_course(session, instructors, topics, course_data):
    courses_repo = Repository(session=session, model=CourseModel)

    if course := courses_repo.get(course_number=course_data["coursenum"]):
        logger.info("Course already exists. Skipping!!!")
        return course

    return courses_repo.create(
        title=course_data["title"],
        course_number=course_data["coursenum"],
        academic_term=course_data["runs"][0]["semester"],
        academic_year=course_data["runs"][0]["year"],
        # We assume that all courses only have one possible level
        level=course_data["runs"][0]["level"][0],
        description=course_data["runs"][0]["short_description"],
        instructors=instructors,
        topics=topics
    )


def parse_course(session, course_data: dict):
    """
    After investigation on the format of the course data,
        this function parses the data and stores it into the DB
    """
    instructors = course_data["runs"][0]["instructors"]
    topics = course_data["topics"]

    instructors = [parse_instructor(session, instructor) for instructor in instructors]
    topics = [parse_topic(session, topic) for topic in topics]
    course = _parse_course(session, instructors, topics, course_data)

    instructors_repo = Repository(session=session, model=InstructorModel)
    courses_repo = Repository(session=session, model=CourseModel)
    print(f"Saved/updated course with ID: {course.id}")
    print(f"Number of Courses now: {courses_repo.query().count()}")
