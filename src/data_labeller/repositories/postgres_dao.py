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