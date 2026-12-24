"""Start the six local HTTP services. Each port has its own request loop."""

import argparse
import logging
import os
import threading
from contextlib import ExitStack, contextmanager
from importlib import import_module
from pathlib import Path

from dotenv import load_dotenv
from flask import abort, request
from werkzeug.serving import make_server

SERVICES = {
    "QRCodeGenerator": 8000,
    "FoodService": 8001,
    "RoomService": 8002,
    "MessageApp": 8003,
    "CheckInApp": 8004,
    "QRContext": 5000,
}
HOST = "127.0.0.1"


def configure(app, port, db):
    app.config.update(
        MAX_CONTENT_LENGTH=128 * 1024, TRUSTED_HOSTS=["127.0.0.1", "localhost"]
    )

    @app.before_request
    def guard():
        origin = request.headers.get("Origin")
        if origin and origin not in (
            f"http://{HOST}:{port}",
            f"http://localhost:{port}",
        ):
            abort(403)
        if request.method == "POST" and request.path != "/api" and not request.is_json:
            abort(415)
        if request.is_json and not isinstance(request.get_json(), dict):
            abort(400)

    @app.after_request
    def headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    if db is not None:

        @app.teardown_appcontext
        def close_session(error):
            db.session.remove()


@contextmanager
def servers(demo):
    os.environ["QR_DEMO"] = "1" if demo else "0"
    if not demo:
        load_dotenv(Path(__file__).resolve().with_name(".env"))
        required = ["SECRET_KEY", "FENIX_CLIENT_ID", "FENIX_CLIENT_SECRET"]
        if not all(os.getenv(key) for key in required):
            raise SystemExit(
                "Set the three values in .env or run python run.py --demo."
            )
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    with ExitStack() as stack:
        for name, port in SERVICES.items():
            service = import_module(f"{name}.{name}")
            app = service.app
            if name == "QRContext":
                with app.app_context():
                    stack.callback(service.db.engine.dispose)
            elif hasattr(service, "db"):
                stack.callback(service.db.engine.dispose)
            configure(
                app, port, getattr(service, "db", None) if name != "QRContext" else None
            )
            server = make_server(HOST, port, app, threaded=False)
            stack.callback(server.server_close)
            thread = threading.Thread(
                target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True
            )
            thread.start()
            stack.callback(thread.join)
            stack.callback(server.shutdown)
        yield


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Use synthetic local accounts and sample places",
    )
    args = parser.parse_args()
    with servers(args.demo):
        print(f"Open http://{HOST}:5000  (Ctrl+C to stop)", flush=True)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass
