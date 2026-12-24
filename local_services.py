"""Local storage, process settings and the admin XML-RPC transport."""

import os
from pathlib import Path
from xmlrpc.server import SimpleXMLRPCDispatcher

from flask import Response, abort, request
from sqlalchemy import create_engine
from sqlalchemy.orm import scoped_session, sessionmaker

ROOT = Path(__file__).resolve().parent
DEMO = os.environ.get("QR_DEMO") == "1"
DATA = Path(os.environ.get("QR_DATA", ROOT / "instance")).resolve() / (
    "demo" if DEMO else "campus"
)
DATA.mkdir(parents=True, exist_ok=True)


def database(name):
    engine = create_engine(f"sqlite:///{DATA / name}")
    return engine, scoped_session(sessionmaker(bind=engine, expire_on_commit=False))


def register_rpc(app):
    dispatcher = SimpleXMLRPCDispatcher(allow_none=True, encoding="utf-8")

    @app.post("/api")
    def handle_rpc():
        if request.mimetype != "text/xml":
            abort(415)
        body = request.get_data()
        if b"<!DOCTYPE" in body.upper():
            abort(400)
        return Response(dispatcher._marshaled_dispatch(body), mimetype="text/xml")

    return dispatcher.register_function
