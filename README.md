# Campus QR services

Scan a room code to check the timetable, find a menu, or share a personal code to connect with another student. This is the integrated second part of a distributed applications team project at Instituto Superior Técnico.

## Run locally

Use Python 3.11 or 3.12. From the project root, create a virtual environment and activate it.

```sh
python -m venv .venv
# Linux or macOS
source .venv/bin/activate
# Windows PowerShell
# .\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
python run.py --demo
```

Open [Campus QR](http://127.0.0.1:5000) and choose **alex**. The demo uses local accounts and sample places. Press Ctrl+C to stop all six services.

1. Open `rooms/1` and check in at the Reading Room. Check out before switching places.
2. Open `restaurants/1` to see the menu, make a reservation or post a review. Each account can make two reservations per restaurant per day.
3. Open `users/sam` and add Sam. In a private browser window, sign in as **sam** and add `users/alex`. Both accounts can now view each other's current location and exchange messages. Open the user code again to refresh the conversation.

Type a code directly or use a QR image on browsers with QR support in the Barcode Detection API. The [generator](http://127.0.0.1:8000) accepts the same text and returns a PNG or SVG.

## Service layout

| Port | Service | Responsibility |
| --- | --- | --- |
| 5000 | QRContext | Browser interface, sessions, access checks and HTTP gateway |
| 8000 | QRCodeGenerator | In-memory QR rendering |
| 8001 | FoodService | Menus, reviews and reservations |
| 8002 | RoomService | Rooms, capacity and schedules |
| 8003 | MessageApp | Conversations |
| 8004 | CheckInApp | Occupancy and check-in history |

The launcher runs a separate local HTTP server per service in one Python process. The room and food services also accept XML-RPC from the optional Tkinter clients. Run `python RoomService/RoomAdminApp.py` or `python FoodService/FoodAdminApp.py` in a second terminal while the services are running.

## Testing

Stop the launcher first. Run `python test_demo.py` to start the services on the same ports with disposable SQLite databases. The checks cover login, QR generation, check-in conflicts, access restrictions, messaging, reviews, reservations and administrative calls.

## Data and configuration

The servers bind to the loopback interface. The internal APIs and admin clients assume a trusted local machine. Keep the ports private and use fictitious data. Demo state is stored in `instance/demo/`. Set `QR_DATA` to an empty directory before starting for a fresh demo.

The optional campus login requires a registered Fenix client that accepts `http://127.0.0.1:5000/login/callback`. Copy `.env.example` to `.env`, set a random session secret and your own client credentials, then run `python run.py`. This mode uses `instance/campus/`. Live sign-in and schedule import depend on the university API and are outside the demo tests.

Keep local databases, keys and environment files out of version control.
