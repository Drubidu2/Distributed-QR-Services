import datetime

from sqlalchemy import Column, DateTime, Index, Integer, String
from sqlalchemy.orm import declarative_base

from local_services import database


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


Base = declarative_base()
engine, session = database("checkin.sqlite")


class CheckIn(Base):
    __tablename__ = "checkin"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, nullable=False, index=True)
    place_name = Column(String, nullable=False, index=True)
    check_in_time = Column(DateTime, nullable=False, default=utc_now)
    check_out_time = Column(DateTime, nullable=True)


Index(
    "one_active_place",
    CheckIn.user_id,
    unique=True,
    sqlite_where=CheckIn.check_out_time.is_(None),
)

Base.metadata.create_all(engine)


def get_active_checkin(user_id: str):
    return (
        session.query(CheckIn)
        .filter(CheckIn.user_id == user_id, CheckIn.check_out_time.is_(None))
        .first()
    )


def create_checkin(user_id: str, place_name: str):
    # Prevent multiple active checkins for same user
    existing = get_active_checkin(user_id)
    if existing:
        return None  # signal already checked in
    ci = CheckIn(user_id=user_id, place_name=place_name, check_in_time=utc_now())
    session.add(ci)
    session.commit()
    return ci


def checkout(user_id: str):
    ci = get_active_checkin(user_id)
    if not ci:
        return None
    ci.check_out_time = utc_now()
    session.commit()
    return ci


def get_checked_in(place_name: str):
    """Return list of user_ids currently checked in to a given place_name."""
    rows = (
        session.query(CheckIn)
        .filter(CheckIn.place_name == place_name, CheckIn.check_out_time.is_(None))
        .all()
    )
    return rows
