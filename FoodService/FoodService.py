import datetime

from flask import Flask, jsonify, request

from local_services import DEMO, register_rpc

from . import FoodServiceDB as db

app = Flask(__name__)
register = register_rpc(app)

MSG_RESTAURANT_NOT_FOUND = "Restaurant not found"
MSG_REVIEW_SUBMITTED = "Review submitted"
MSG_RESTAURANT_ALREADY_EXISTS = "Restaurant already exists"


@register
def create_restaurant(name):
    """Create restaurant with auto-increment room_id."""
    # Check if a restaurant with the same name already exists
    existing = db.session.query(db.Restaurant).filter_by(name=name).first()
    if existing:
        return {"status": "error", "message": MSG_RESTAURANT_ALREADY_EXISTS}

    room_id = db.create_restaurant(name)
    return {"status": "created", "room_id": room_id}


@register
def get_restaurants():
    """Return all restaurants with their IDs and names."""
    return [{"name": row.name, "room_id": row.room_id} for row in db.get_restaurants()]


@register
def update_menu(room_id, menu):
    restaurant = db.get_restaurant_by_id(room_id)
    if restaurant is None:
        return {"status": "error", "message": MSG_RESTAURANT_NOT_FOUND}

    if not isinstance(menu, list) or not all(
        isinstance(item, str) and item.strip() for item in menu
    ):
        return {"status": "error", "message": "Expected a list of menu items"}
    db.session.query(db.Menu).filter_by(restaurant_id=room_id).delete()
    db.session.add_all(
        [db.Menu(item=item.strip(), restaurant_id=room_id) for item in menu]
    )
    db.session.commit()
    return {"status": "ok"}


@register
def get_reviews(room_id):
    restaurant = db.get_restaurant_by_id(room_id)
    if restaurant is None:
        return {"status": "error", "message": MSG_RESTAURANT_NOT_FOUND}

    reviews = [
        {
            "user_id": row.user_id,
            "timestamp": row.timestamp,
            "review": row.review,
            "rating": getattr(row, "rating", None),
        }
        for row in db.get_reviews(room_id)
    ]

    return {"status": "ok", "reviews": reviews}


@app.route("/api/restaurants", methods=["GET"])
def api_restaurants():
    restaurants = [{"room_id": r.room_id, "name": r.name} for r in db.get_restaurants()]
    return jsonify(restaurants)


@app.route("/api/<int:room_id>/menu", methods=["GET"])
def api_menu(room_id):
    restaurant = db.get_restaurant_by_id(room_id)
    if restaurant is None:
        return jsonify({"error": MSG_RESTAURANT_NOT_FOUND}), 404
    menu = [
        row.item
        for row in db.session.query(db.Menu).filter_by(restaurant_id=restaurant.room_id)
    ]
    return jsonify({"name": restaurant.name, "menu": menu})


@app.route("/api/<int:room_id>/review/<user_id>", methods=["POST"])
def api_review(room_id, user_id):
    # Expect JSON body: { "review": "...", "rating": 4 }
    restaurant = db.get_restaurant_by_id(room_id)
    if restaurant is None:
        return jsonify({"error": MSG_RESTAURANT_NOT_FOUND}), 404
    body = request.get_json(silent=True) or {}

    review_text = body.get("review")
    rating = body.get("rating", 5)
    if not isinstance(review_text, str) or not 1 <= len(review_text.strip()) <= 1000:
        return {"error": "Enter a review of up to 1000 characters."}, 400
    if type(rating) is not int or not 1 <= rating <= 5:
        return {"error": "Choose a rating from 1 to 5."}, 400
    db.create_review(review_text.strip(), user_id, room_id, rating)
    return {"status": "ok"}


@app.get("/api/<int:room_id>/reviews")
def api_get_reviews(room_id):
    result = get_reviews(room_id)
    return result, 200 if result["status"] == "ok" else 404


@app.route("/api/<int:room_id>/reserve", methods=["POST"])
def api_reserve(room_id):
    restaurant = db.get_restaurant_by_id(room_id)
    if restaurant is None:
        return jsonify({"error": MSG_RESTAURANT_NOT_FOUND}), 404
    body = request.get_json(silent=True) or {}
    user_id = body.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id required"}), 400

    today = datetime.date.today().isoformat()
    recent = (
        db.session.query(db.Reservation)
        .filter_by(user_id=user_id, restaurant_id=room_id)
        .filter(db.Reservation.timestamp.startswith(today))
        .count()
    )
    if recent >= 2:
        return {"error": "You already have two reservations here today."}, 409
    return {"status": "ok", "reservation_id": db.create_reservation(user_id, room_id)}


if DEMO and not db.get_restaurants():
    restaurant = db.create_restaurant("Garden Cafe")
    update_menu(restaurant, ["Vegetable soup", "Grilled sea bass", "Lemon tart"])
db.session.remove()
