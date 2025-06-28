import logging
from .models import CourseModel, InstructorModel, TopicModel, Repository

logging.basicConfig(level=logging.INFO, handlers=[logging.StreamHandler()])
logger = logging.getLogger(__name__)


def parse_instructor(session, instructor):
    title = instructor.split(" ")[0]
    last_name = instructor.split(" ")[-1]
    first_name = (
        instructor.removeprefix(title).removesuffix(last_name).rstrip().lstrip()
    )

    instructors_repo = Repository(session=session, model=InstructorModel)
    return instructors_repo.get_or_create(
        title=title.replace(".", ""), first_name=first_name, last_name=last_name
    )


def parse_topic(session, topic):
    topics_repo = Repository(session=session, model=TopicModel)
    return topics_repo.get_or_create(name=topic)


def _parse_course(session, instructors, topics, course_data):
    courses_repo = Repository(session=session, model=CourseModel)

    if course := courses_repo.get(course_number=course_data["coursenum"]):
        logger.info("Course already exists. Skipping!!!")
        return course

    course_url = f"https://ocw.mit.edu/{course_data['runs'][0]['slug']}/"

    start_date = course_data["runs"][0].get("best_start_date")
    end_date = course_data["runs"][0].get("best_end_date")
    return courses_repo.create(
        title=course_data["title"],
        url=course_url,
        start_date=start_date,
        end_date=end_date,
        course_number=course_data["coursenum"],
        academic_term=course_data["runs"][0]["semester"],
        academic_year=course_data["runs"][0]["year"],
        # We assume that all courses only have one possible level
        level=course_data["runs"][0]["level"][0],
        description=course_data["runs"][0]["short_description"],
        image_src=course_data["image_src"],
        instructors=instructors,
        topics=topics,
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

    courses_repo = Repository(session=session, model=CourseModel)
    print(f"Saved/updated course with ID: {course.id}")
    print(f"Number of Courses now: {courses_repo.query().count()}")
