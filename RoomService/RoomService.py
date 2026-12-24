import datetime

import requests
from flask import Flask, jsonify

from local_services import DEMO, register_rpc

from . import RoomServiceDB as db

app = Flask(__name__)
register = register_rpc(app)

MSG_ROOM_NOT_FOUND = "Room not found"
MSG_ROOM_ALREADY_EXISTS = "Room already exists"


@register
def create_room(name, capacity=None):
    """Create room with auto-increment room_id.

    Capacity is required. If capacity is missing or invalid, return an error.
    """
    existing = db.session.query(db.Room).filter_by(name=name).first()
    if existing:
        return {"status": "error", "message": MSG_ROOM_ALREADY_EXISTS}
    # capacity must be provided and be a positive integer
    try:
        if capacity is None:
            return {"status": "error", "message": "capacity required"}
        cap = int(capacity)
        if cap <= 0:
            return {"status": "error", "message": "capacity must be a positive integer"}
    except Exception:
        return {"status": "error", "message": "invalid capacity"}

    room_id = db.create_room_with_capacity(name, cap)
    return {"status": "created", "room_id": room_id}


@register
def set_room_type(room_id, room_type):
    room = db.get_room_by_id(room_id)
    if room is None:
        return {"status": "error", "message": MSG_ROOM_NOT_FOUND}

    if room_type not in ("class", "study"):
        return {"status": "error", "message": "Invalid room type"}
    room.room_type = room_type
    db.session.commit()
    return {"status": "ok"}


@register
def get_rooms():
    return [
        {
            "name": row.name,
            "room_id": row.room_id,
            "type": getattr(row, "room_type", "class"),
            "capacity": getattr(row, "capacity", None),
        }
        for row in db.get_rooms()
    ]


@register
def update_schedule(room_id, events):
    room = db.get_room_by_id(room_id)
    if room is None:
        return {"status": "error", "message": MSG_ROOM_NOT_FOUND}
    # Validate that each event.day is in DD/MM/YYYY format (strict)

    try:
        if not isinstance(events, list):
            raise ValueError
        for event in events:
            datetime.datetime.strptime(event["day"], "%d/%m/%Y")
            start = datetime.datetime.strptime(
                event.get("start") or event["slot_start"], "%H:%M"
            )
            end = datetime.datetime.strptime(
                event.get("end") or event["slot_end"], "%H:%M"
            )
            if start >= end:
                raise ValueError
    except (ValueError, TypeError, KeyError, AttributeError):
        return {
            "status": "error",
            "message": "Expected DD/MM/YYYY and an increasing HH:MM interval.",
        }
    db.delete_schedule(room_id)
    db.create_schedule(room_id, events)
    return {"status": "ok"}


@register
def get_schedule(room_id):
    room = db.get_room_by_id(room_id)
    if room is None:
        return {"status": "error", "message": MSG_ROOM_NOT_FOUND}
    # Study rooms do not have schedules
    if getattr(room, "room_type", "class") == "study":
        schedule = []
    else:
        schedule = [
            {
                "name": row.name,
                "course_id": row.course_id,
                "day": row.day,
                "slot_start": row.slot_start,
                "slot_end": row.slot_end,
                "type": row.type,
            }
            for row in db.get_schedule(room_id)
        ]

    schedule.sort(
        key=lambda e: (
            datetime.datetime.strptime(e["day"], "%d/%m/%Y"),
            e["slot_start"],
        )
    )
    return {
        "status": "ok",
        "room": {
            "name": room.name,
            "room_id": room.room_id,
            "capacity": room.capacity,
            "type": room.room_type,
        },
        "schedule": schedule,
    }


@register
def updateFromFenix(room_id):
    return updateRoomFromFenix(room_id, room_id)


@register
def updateRoomFromFenix(local_room_id, fenix_space_id):
    if DEMO or not str(fenix_space_id).isdigit():
        return {
            "status": "error",
            "message": "Fenix import requires campus mode and a numeric space ID.",
        }
    try:
        response = requests.get(
            f"https://fenix.tecnico.ulisboa.pt/api/fenix/v1/spaces/{fenix_space_id}",
            timeout=10,
        )
        response.raise_for_status()
        events = response.json()["events"]
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return {"status": "error", "message": "Could not read the schedule."}
    return update_schedule(local_room_id, events)


@app.get("/api/rooms")
def api_rooms():
    return jsonify(get_rooms())


@app.get("/api/<int:room_id>/schedule")
def api_schedule(room_id):
    result = get_schedule(room_id)
    return result, 200 if result["status"] == "ok" else 404


if DEMO and not db.get_rooms():
    study = db.create_room_with_capacity("Reading Room", 12)
    set_room_type(study, "study")
    lecture = db.create_room_with_capacity("Lab 2", 20)
    update_schedule(
        lecture,
        [
            {
                "day": datetime.date.today().strftime("%d/%m/%Y"),
                "start": "00:00",
                "end": "23:59",
                "type": "LAB",
                "course": {"id": 101, "name": "Network lab"},
            }
        ],
    )
db.session.remove()
