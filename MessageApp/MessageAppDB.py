import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.orm import declarative_base

from local_services import database


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


Base = declarative_base()
engine, session = database("messages.sqlite")


class Message(Base):
    __tablename__ = "message"
    id = Column(Integer, primary_key=True, autoincrement=True)
    sender = Column(String, nullable=False)
    recipient = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=utc_now)


Base.metadata.create_all(engine)


def send_message(sender, recipient, content):
    msg = Message(sender=sender, recipient=recipient, content=content)
    session.add(msg)
    session.commit()
    return msg.id


def list_messages_by_recipient(recipient):
    return (
        session.query(Message)
        .filter(Message.recipient == recipient)
        .order_by(Message.timestamp.desc())
        .all()
    )
