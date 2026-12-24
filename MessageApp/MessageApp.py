from flask import Flask, request

from . import MessageAppDB as db

app = Flask(__name__)


def message_json(row):
    return {
        "sender": row.sender,
        "recipient": row.recipient,
        "message": row.content,
        "timestamp": row.timestamp.isoformat() + "Z",
    }


@app.post("/api/sendmessage/<sender>")
def api_send_message(sender):
    data = request.get_json()
    destination = data.get("destination")
    message = data.get("message")
    if (
        not destination
        or not isinstance(message, str)
        or not 1 <= len(message.strip()) <= 2000
    ):
        return {"error": "Enter a message of up to 2000 characters."}, 400
    return {"id": db.send_message(sender, destination, message.strip())}, 201


@app.get("/api/messagesreceived/<recipient>")
def api_messages_received(recipient):
    return {
        "messages": [
            message_json(row) for row in db.list_messages_by_recipient(recipient)
        ]
    }


@app.get("/api/conversation/<user>/<friend>")
def api_conversation(user, friend):
    message = db.Message
    rows = (
        db.session.query(message)
        .filter(
            ((message.sender == user) & (message.recipient == friend))
            | ((message.sender == friend) & (message.recipient == user))
        )
        .order_by(message.id)
        .all()
    )
    return {"messages": [message_json(row) for row in rows]}
