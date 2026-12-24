"""Exercise the local HTTP and XML-RPC services with disposable data."""

import os
import tempfile
from contextlib import ExitStack
from xmlrpc.client import ServerProxy

import requests

from run import servers

ROOT = "http://127.0.0.1:5000"


def expect(client, route, status=200, body=None):
    response = client.request(
        "POST" if body is not None else "GET", ROOT + route, json=body, timeout=8
    )
    if response.status_code != status:
        raise AssertionError(
            f"{route} returned {response.status_code}, expected {status}"
        )
    return response


def test_demo():
    with ExitStack() as stack:
        folder = stack.enter_context(tempfile.TemporaryDirectory())
        os.environ["QR_DATA"] = folder
        stack.enter_context(servers(True))
        a = stack.enter_context(requests.Session())
        b = stack.enter_context(requests.Session())
        assert "Campus QR" in expect(a, "/").text
        expect(a, "/demo", 400, {"username": "unknown"})
        expect(a, "/api/friends/alex", 401)
        for client, name in ((a, "alex"), (b, "sam")):
            expect(client, "/demo", body={"username": name})
        assert expect(a, "/api/generate_qr").content.startswith(b"\x89PNG")
        assert expect(a, "/api/rooms/1").json()["room"]["capacity"] == 12
        expect(a, "/api/check_in/rooms/1/alex", body={})
        expect(a, "/api/check_in/restaurants/1/alex", 409, {})
        expect(b, "/api/check_in/rooms/2/sam", 403, {})
        expect(b, "/api/check_out/alex", 403, {})
        expect(b, "/api/location/alex", 403)
        expect(a, "/api/add_friend", body={"friend": "sam"})
        expect(b, "/api/location/alex", 403)
        expect(b, "/api/add_friend", body={"friend": "alex"})
        assert expect(b, "/api/location/alex").json()["place"] == "rooms/1"
        expect(
            a, "/api/sendmessage/alex", body={"destination": "sam", "message": "Hello"}
        )
        assert (
            expect(b, "/api/conversation/sam/alex").json()["messages"][0]["message"]
            == "Hello"
        )
        expect(b, "/api/messagesreceived/alex", 403)
        expect(a, "/api/check_out/alex", body={})
        expect(a, "/api/1/review/alex", 400, {"rating": 6, "review": "Soup"})
        expect(a, "/api/1/review/alex", body={"rating": 4, "review": "Soup"})
        assert len(expect(a, "/api/1/reviews").json()["reviews"]) == 1
        for status in (200, 200, 409):
            expect(a, "/api/1/reserve", status, {})
        with ServerProxy("http://127.0.0.1:8001/api") as food:
            assert food.update_menu(1, ["Soup"])["status"] == "ok"
            assert expect(a, "/api/restaurants/1").json()["menu"] == ["Soup"]
        with ServerProxy("http://127.0.0.1:8002/api") as rooms:
            assert rooms.create_room("Annex", 8)["status"] == "created"
            assert (
                rooms.update_schedule(2, [{"day": "31/02/2025"}])["status"] == "error"
            )
        expect(a, "/api/remove_friend", body={"friend": "sam"})
        expect(b, "/api/conversation/sam/alex", 403)
        expect(b, "/logout", body={})
        expect(b, "/api/generate_qr", 401)


if __name__ == "__main__":
    test_demo()
    print("Demo checks passed.")
