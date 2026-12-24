"""Session handling and HTTP gateway for the campus services."""

import datetime as dt
import os
import re
import secrets
from urllib.parse import urlencode

import requests
from flask import Flask, Response, abort, redirect, render_template, request, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.exceptions import HTTPException

from local_services import DATA, DEMO

app = Flask(__name__)
app.config.update(
    SECRET_KEY=secrets.token_hex(32) if DEMO else os.environ["SECRET_KEY"],
    SQLALCHEMY_DATABASE_URI=f"sqlite:///{DATA / 'users.sqlite'}",
    SESSION_COOKIE_NAME="qr_demo" if DEMO else "qr_campus",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
db = SQLAlchemy(app)
FENIX = "https://fenix.tecnico.ulisboa.pt"
CALLBACK = "http://127.0.0.1:5000/login/callback"
DEMO_USERS = ("alex", "sam")
http = requests.Session()
http.trust_env = False


class User(db.Model):
    username = db.Column(db.String(64), primary_key=True)


class Enrollments(db.Model):
    istid = db.Column(db.String(64), primary_key=True)
    courseid = db.Column(db.String(64), primary_key=True)
    coursename = db.Column(db.String(256))


class Friend(db.Model):
    owner = db.Column(db.String(64), primary_key=True)
    friend = db.Column(db.String(64), primary_key=True)


with app.app_context():
    db.create_all()
    if DEMO:
        for name in DEMO_USERS:
            db.session.merge(User(username=name))
        db.session.merge(
            Enrollments(istid="alex", courseid="101", coursename="Network lab")
        )
        db.session.commit()


@app.errorhandler(HTTPException)
def error(exc):
    return {"error": exc.description}, exc.code


@app.errorhandler(requests.RequestException)
def unavailable(exc):
    return {"error": "A campus service is unavailable."}, 502


def require_user(expected=None):
    username = session.get("username")
    if not username:
        abort(401, "Sign in first.")
    if expected is not None and username != expected:
        abort(403, "This action belongs to a different account.")
    return username


def service(port, path, payload=None):
    response = http.request(
        "POST" if payload is not None else "GET",
        f"http://127.0.0.1:{port}/api/{path}",
        json=payload,
        timeout=4,
        allow_redirects=False,
    )
    if response.status_code >= 500:
        abort(502, "The service could not complete this request.")
    data = response.json()
    if not response.ok:
        abort(
            response.status_code,
            data.get("error", data.get("message", "Invalid request.")),
        )
    return data


@app.get("/")
def index():
    return render_template(
        "qrcontext.html",
        username=session.get("username"),
        demo=DEMO,
        accounts=DEMO_USERS,
    )


@app.post("/demo")
def demo_login():
    if not DEMO:
        abort(404)
    username = request.get_json().get("username")
    if username not in DEMO_USERS:
        abort(400, "Unknown demo account.")
    session.clear()
    session["username"] = username
    return {"username": username}


@app.get("/login")
def login():
    if DEMO:
        abort(404)
    session["state"] = secrets.token_urlsafe(32)
    params = {
        "client_id": os.environ["FENIX_CLIENT_ID"],
        "response_type": "code",
        "redirect_uri": CALLBACK,
        "state": session["state"],
        "scope": "openid profile",
    }
    return redirect(FENIX + "/oauth/userdialog?" + urlencode(params))


@app.get("/login/callback")
def callback():
    if DEMO:
        abort(404)
    expected = session.pop("state", None)
    code = request.args.get("code")
    if (
        not expected
        or not code
        or not secrets.compare_digest(
            expected.encode(), request.args.get("state", "").encode()
        )
    ):
        abort(400, "Invalid sign-in request.")
    token = requests.post(
        FENIX + "/oauth/access_token",
        data={
            "code": code,
            "redirect_uri": CALLBACK,
            "grant_type": "authorization_code",
        },
        auth=(os.environ["FENIX_CLIENT_ID"], os.environ["FENIX_CLIENT_SECRET"]),
        timeout=8,
    )
    token.raise_for_status()
    access = token.json().get("access_token")
    if not access:
        abort(502, "Missing sign-in token.")
    headers = {"Authorization": "Bearer " + access}
    person = requests.get(FENIX + "/api/fenix/v1/person", headers=headers, timeout=8)
    person.raise_for_status()
    username = person.json().get("username")
    if not isinstance(username, str) or not re.fullmatch(
        r"[a-zA-Z0-9_-]{1,64}", username
    ):
        abort(502, "Invalid campus ID.")
    response = requests.get(
        FENIX + "/api/fenix/v1/person/courses", headers=headers, timeout=8
    )
    response.raise_for_status()
    data = response.json()
    courses = data.get("enrolments") or data.get("courses") or []
    db.session.merge(User(username=username))
    Enrollments.query.filter_by(istid=username).delete()
    for course in courses:
        if course.get("id") is not None:
            db.session.merge(
                Enrollments(
                    istid=username,
                    courseid=str(course["id"]),
                    coursename=course.get("name") or course.get("title"),
                )
            )
    db.session.commit()
    session.clear()
    session["username"] = username
    return redirect("/")


@app.post("/logout")
def logout():
    session.clear()
    return {"status": "ok"}


@app.get("/api/whoami")
def whoami():
    return {"username": session.get("username")}


@app.get("/api/enrollments/<user>")
def enrollments(user):
    require_user(user)
    return {
        "courses": [
            {"id": e.courseid, "name": e.coursename}
            for e in Enrollments.query.filter_by(istid=user)
        ]
    }


@app.get("/api/restaurants/<int:place>")
def restaurant(place):
    return service(8001, f"{place}/menu")


@app.get("/api/rooms/<int:place>")
def room(place):
    return service(8002, f"{place}/schedule")


@app.get("/api/<int:place>/reviews")
def reviews(place):
    return service(8001, f"{place}/reviews")


@app.post("/api/<int:place>/review/<user>")
def review(place, user):
    require_user(user)
    return service(8001, f"{place}/review/{user}", request.get_json())


@app.post("/api/<int:place>/reserve")
def reserve(place):
    user = require_user(request.get_json().get("user_id"))
    return service(8001, f"{place}/reserve", {"user_id": user})


def check_class(events, user):
    now = dt.datetime.now()
    courses = {row.courseid for row in Enrollments.query.filter_by(istid=user)}
    for event in events:
        start = dt.datetime.strptime(
            event["day"] + " " + event["slot_start"], "%d/%m/%Y %H:%M"
        )
        end = dt.datetime.strptime(
            event["day"] + " " + event["slot_end"], "%d/%m/%Y %H:%M"
        )
        if start - dt.timedelta(minutes=15) <= now < end and (
            event["type"] == "GENERIC" or event["course_id"] in courses
        ):
            return
    abort(403, "No eligible class is in progress or starting within 15 minutes.")


def place_key(kind, place):
    if kind not in ("rooms", "restaurants"):
        abort(404)
    return f"{kind}/{place}"


@app.post("/api/check_in/<kind>/<int:place>/<user>")
def check_in(kind, place, user):
    require_user(user)
    key = place_key(kind, place)
    payload = {}
    if kind == "rooms":
        info = room(place)
        payload["capacity"] = info["room"]["capacity"]
        if info["room"]["type"] == "class":
            check_class(info["schedule"], user)
    else:
        restaurant(place)
    return service(8004, f"check_in/{key}/{user}", payload)


@app.post("/api/check_out/<user>")
def check_out(user):
    require_user(user)
    return service(8004, f"check_out/{user}", {})


@app.get("/api/checked_in/<kind>/<int:place>")
def occupancy(kind, place):
    require_user()
    return service(8004, "checked_in/" + place_key(kind, place))


def connected(user, friend):
    return db.session.get(Friend, (user, friend)) and db.session.get(
        Friend, (friend, user)
    )


def require_friend(user, friend):
    require_user(user)
    if not isinstance(friend, str) or not connected(user, friend):
        abort(403, "Both accounts must add each other first.")


@app.get("/api/location/<user>")
def location(user):
    me = require_user()
    if user != me:
        require_friend(me, user)
    return service(8004, "location/" + user)


@app.get("/api/friends/<owner>")
def friends(owner):
    require_user(owner)
    rows = Friend.query.filter_by(owner=owner).order_by(Friend.friend)
    return {
        "friends": [
            {"username": row.friend, "confirmed": bool(connected(owner, row.friend))}
            for row in rows
        ]
    }


@app.post("/api/add_friend")
@app.post("/api/remove_friend")
def change_friend():
    data = request.get_json()
    me = require_user(data.get("owner"))
    other = data.get("friend")
    if not isinstance(other, str) or other == me or not db.session.get(User, other):
        abort(400, "Choose another registered user.")
    if request.path == "/api/add_friend":
        db.session.merge(Friend(owner=me, friend=other))
    else:
        for key in [(me, other), (other, me)]:
            row = db.session.get(Friend, key)
            if row:
                db.session.delete(row)
    db.session.commit()
    return friends(me)


@app.post("/api/sendmessage/<user>")
def send_message(user):
    payload = request.get_json()
    require_friend(user, payload.get("destination"))
    return service(8003, "sendmessage/" + user, payload)


@app.get("/api/messagesreceived/<user>")
def messages_received(user):
    require_user(user)
    return service(8003, "messagesreceived/" + user)


@app.get("/api/conversation/<user>/<friend>")
def conversation(user, friend):
    require_friend(user, friend)
    return service(8003, f"conversation/{user}/{friend}")


@app.get("/api/generate_qr")
def qr():
    user = require_user()
    image = http.post(
        "http://127.0.0.1:8000/generate", json={"text": "users/" + user}, timeout=4
    )
    image.raise_for_status()
    return Response(image.content, mimetype="image/png")
