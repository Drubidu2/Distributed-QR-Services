from flask import Flask, request

from . import CheckInAppDB as db

app = Flask(__name__)


@app.post("/api/check_in/<path:place_id>/<user_id>")
def api_check_in(place_id, user_id):
    capacity = request.get_json().get("capacity")
    if capacity is not None and len(db.get_checked_in(place_id)) >= capacity:
        return {"error": "This room is full."}, 409
    if not db.create_checkin(user_id, place_id):
        return {"error": "Check out of your current location first."}, 409
    return {"status": "ok", "place": place_id}


@app.post("/api/check_out/<user_id>")
def api_check_out(user_id):
    if not db.checkout(user_id):
        return {"error": "You are not checked in."}, 409
    return {"status": "ok"}


@app.get("/api/checked_in/<path:place_id>")
def api_checked_in(place_id):
    return {"count": len(db.get_checked_in(place_id))}


@app.get("/api/location/<user_id>")
def api_location(user_id):
    row = db.get_active_checkin(user_id)
    return {"place": row.place_name if row else None}
