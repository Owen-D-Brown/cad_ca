from dataclasses import dataclass
from enum import Enum

from sqlalchemy import text, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.mutable import MutableList

from data_labeller.db import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    cognito_sub = db.Column(db.Text, nullable=False, unique=True)

    projects = db.relationship("Project", back_populates="user", cascade="all, delete-orphan")


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    content = db.Column("text", db.Text, nullable=False)
    processed = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    potential_labels = db.Column(
        MutableList.as_mutable(JSONB),
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )

    confirmed_labels = db.Column(
        MutableList.as_mutable(JSONB),
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )

    user = db.relationship("User", back_populates="projects")


class DbStatus(Enum):
    SUCCESS = "Success"
    FAILED = "Failed"

@dataclass
class DbResult:
    status: DbStatus
    user: User | None = None
    project: Project | None = None
    error: str | None = None

def create_tables(app):
    with app.app_context():
        db.create_all()

def get_or_create_user(cognito_sub: str) -> DbResult:
    user = db.session.scalar(select(User).where(User.cognito_sub == cognito_sub))

    if user is not None:
        return DbResult(status=DbStatus.SUCCESS, user=user)

    user = User(cognito_sub=cognito_sub)
    try:
        db.session.add(user)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return DbResult(status=DbStatus.FAILED, error="An issue has occured")

    user = db.session.scalar(select(User).where(User.cognito_sub == cognito_sub))
    return DbResult(status=DbStatus.SUCCESS, user = user)

def save_project(user_id: int, content: str, labels: list[dict]):
    project = Project(user_id=user_id, content=content, potential_labels=labels, processed=True)
    try:
        db.session.add(project)
        db.session.commit()
        return DbResult(status=DbStatus.SUCCESS, project=project)
    except SQLAlchemyError:
        db.session.rollback()
        return DbResult(status=DbStatus.FAILED, error="An error has occured please try again later.")

# stoping for a sec, takes project id and labels, gets the project, sets the predicted labels anew, commits
def update_potential_labels(user_id, project_id, labels):
    project = get_project(user_id, project_id)
    project.potential_labels = labels

    try:
        db.session.commit()
        return DbResult(status=DbStatus.SUCCESS, project=project)
    except SQLAlchemyError:
        db.session.rollback()
        return DbResult(status=DbStatus.FAILED, error="an error has occurred please try again later.")

def get_projects(user_id: int) -> list[Project]:
    return db.session.scalars(
        select(Project)
        .where(Project.user_id == user_id)
        .order_by(Project.id.desc())
    ).all()

def get_project(user_id: int, project_id: int) -> Project | None:
    return db.session.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.user_id == user_id,
            )
    )

def confirm_project_label(user_id, project_id, label_index):
    project = get_project(user_id, project_id)
    label = project.potential_labels.pop(label_index)
    project.confirmed_labels.append(label)

    try:
        db.session.commit()
        return DbResult(status=DbStatus.SUCCESS, project=project)
    except SQLAlchemyError:
        db.session.rollback()
        return DbResult(status=DbStatus.FAILED, error="an issue has occured please try again.")


def delete_project_label(user_id, project_id, label_index):
    project = get_project(user_id, project_id)
    project.confirmed_labels.pop(label_index)

    try:
        db.session.commit()
        return DbResult(status=DbStatus.SUCCESS, project=project)
    except SQLAlchemyError:
        db.session.rollback()
        return DbResult(status=DbStatus.FAILED, error="an issue has occurred please try again.")

def delete_project_record(user_id, project_id):
    project = get_project(user_id, project_id)

    try:
        db.session.delete(project)
        db.session.commit()
        return DbResult(status=DbStatus.SUCCESS)
    except SQLAlchemyError:
        db.session.rollback()
        return DbResult(status=DbStatus.FAILED, error="an issue has occured please try again later")