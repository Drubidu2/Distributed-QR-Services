from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import declarative_base, relationship

from local_services import database

Base = declarative_base()
engine, session = database("rooms.sqlite")


class Room(Base):
    __tablename__ = "room"
    # Match FoodService: autoincrement integer ID, named room_id
    room_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    # type of room: 'class' (classroom) or 'study' (study room)
    room_type = Column(String, nullable=False, default="class")
    # capacity of the room (number of seats)
    # Make capacity non-nullable with a sensible default (30)
    capacity = Column(Integer, nullable=False, default=30)

    def __repr__(self):
        return f"<Room(name='{self.name}', room_id='{self.room_id}')>"


class Schedule(Base):
    __tablename__ = "schedule"
    id = Column(Integer, primary_key=True)
    slot_start = Column(String, nullable=False)
    slot_end = Column(String, nullable=False)
    day = Column(String, nullable=False)
    name = Column(String, nullable=False)
    course_id = Column(String, nullable=True)
    type = Column(String, nullable=False)
    # FK now references integer room.room_id
    room_id = Column(Integer, ForeignKey("room.room_id"))
    room = relationship("Room", back_populates="schedule")

    def __repr__(self):
        return f"<Schedule(day='{self.day}', start='{self.slot_start}', end='{self.slot_end}', name='{self.name}')>"


Room.schedule = relationship("Schedule", order_by=Schedule.id, back_populates="room")

Base.metadata.create_all(engine)


def create_room_with_capacity(name, capacity=30):
    try:
        cap = int(capacity) if capacity is not None else 30
    except Exception:
        cap = 30
    room = Room(name=name, room_type="class", capacity=cap)
    session.add(room)
    session.commit()
    return room.room_id


def get_room_by_id(room_id):
    return session.get(Room, room_id)


def get_rooms():
    return session.query(Room).all()


def create_schedule(room_id, events):
    for event in events:
        # Supports Fenix events or generic payloads
        evt_type = event.get("type", "GENERIC")
        name = (
            event.get("title")
            if evt_type == "GENERIC"
            else event.get("course", {}).get("name")
        )
        course_id = None if evt_type == "GENERIC" else event.get("course", {}).get("id")
        start = event.get("start") or event.get("slot_start") or ""
        end = event.get("end") or event.get("slot_end") or ""

        schedule = Schedule(
            day=event.get("day", ""),
            slot_start=start,
            slot_end=end,
            room_id=room_id,
            name=name or "",
            course_id=str(course_id) if course_id is not None else None,
            type=evt_type,
        )
        session.add(schedule)
    session.commit()


def delete_schedule(room_id):
    session.query(Schedule).filter_by(room_id=room_id).delete()


def get_schedule(room_id):
    return session.query(Schedule).filter_by(room_id=room_id).all()
