import tkinter as tk
import tkinter.simpledialog as simpledialog
from tkinter import messagebox, ttk
from xmlrpc import client

proxy = client.ServerProxy("http://127.0.0.1:8002/api", allow_none=True)

# Styling constants
BG = "#0a6bce"
PANEL_BG = "#0f4d86"
CONTENT_BG = "#013858"
FG = "#ffffff"
ACCENT = "#1db954"
DANGER = "#d00000"
FONT_TITLE = ("Arial", 18, "bold")
FONT_LABEL = ("Arial", 10, "bold")
FONT_BTN = ("Arial", 9, "bold")
FONT_BASE = ("Arial", 9)

from datetime import date, datetime

# Admin now requires explicit date input in DD/MM/YYYY format
DEFAULT_DATE = date.today().strftime("%d/%m/%Y")
TIME = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)]
TYPES = ["GENERIC", "LECTURE", "LAB", "TUTORIAL"]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Room Admin")
        self.geometry("960x640")
        self.configure(bg=BG)
        self.events = []
        self.eid = 0
        self.current = None
        self.edit = None
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", pady=6)
        tk.Label(top, text="Room Admin", bg=BG, fg=FG, font=FONT_TITLE).pack(
            side="left", padx=12
        )
        self._btn(top, "Rooms", self.ui_rooms).pack(side="left", padx=4)
        self._btn(top, "Create Room", self.ui_create).pack(side="left", padx=4)
        self._btn(top, "Quit", self.destroy, bg=DANGER).pack(side="right", padx=8)
        self.body = tk.Frame(self, bg=CONTENT_BG, bd=2, relief="groove")
        self.body.pack(fill="both", expand=True, padx=14, pady=10)
        self.ui_rooms()

    # Utility widgets
    def _btn(self, parent, text, cmd, bg=ACCENT):
        return tk.Button(
            parent,
            text=text,
            command=cmd,
            font=FONT_BTN,
            bg=bg,
            fg="white",
            activebackground=bg,
            relief="flat",
            cursor="hand2",
        )

    def rpc(self, name, *a):
        try:
            return getattr(proxy, name)(*a)
        except Exception as e:
            messagebox.showerror("Error", e)
            return None

    def next_id(self):
        self.eid += 1
        return self.eid

    def reset_form(self):
        self.d.set(DEFAULT_DATE)
        self.s.set("08:00")
        self.e.set("09:00")
        self.t.set(TYPES[0])
        self.n.set("")
        self.c.set("")
        self.edit = None

    def sorted_events(self):
        # Sort by date (DD/MM/YYYY) then start then end. Non-parseable dates go last.
        def parse_date_key(s):
            try:
                parts = str(s).split("/")
                if len(parts) != 3:
                    raise ValueError
                d = int(parts[0])
                m = int(parts[1])
                y = int(parts[2])
                return (y, m, d)
            except Exception:
                return (9999, 12, 31)

        return sorted(
            self.events,
            key=lambda x: (parse_date_key(x.get("day")), x.get("start"), x.get("end")),
        )

    # Rooms + schedule editor
    def ui_rooms(self):
        for w in self.body.winfo_children():
            w.destroy()
        outer = tk.Frame(self.body, bg=CONTENT_BG)
        outer.pack(fill="both", expand=True)
        left = tk.Frame(outer, bg=PANEL_BG, bd=1, relief="ridge")
        left.pack(side="left", fill="y", padx=(0, 10), pady=8)
        tk.Label(left, text="Rooms", bg=PANEL_BG, fg=FG, font=FONT_LABEL).pack(
            anchor="w", padx=8, pady=(6, 4)
        )
        self.lb = tk.Listbox(
            left,
            activestyle="none",
            bg="#0e3d68",
            fg=FG,
            selectbackground="#15528a",
            relief="flat",
            width=24,
        )
        self.lb.pack(fill="y", expand=True, padx=8, pady=(0, 6))
        self._btn(left, "Refresh", self.refresh_rooms).pack(
            fill="x", padx=8, pady=(0, 8)
        )
        self._btn(left, "Change Type", self.change_room_type, bg="#6c757d").pack(
            fill="x", padx=8, pady=(0, 8)
        )
        self._btn(left, "Update from Fenix", self.update_from_fenix, bg="#28a745").pack(
            fill="x", padx=8, pady=(0, 8)
        )
        self.lb.bind("<<ListboxSelect>>", lambda *_: self.load_room())

        right = tk.Frame(outer, bg=PANEL_BG, bd=1, relief="ridge")
        right.pack(side="left", fill="both", expand=True, pady=8)
        head = tk.Frame(right, bg=PANEL_BG)
        head.pack(fill="x")
        self.status = tk.StringVar(value="Select a room")
        tk.Label(
            head, textvariable=self.status, bg=PANEL_BG, fg=FG, font=FONT_LABEL
        ).pack(side="left", padx=10, pady=8)
        self._btn(head, "Load", self.load_existing, bg="#1d62d5").pack(
            side="right", padx=4
        )
        self._btn(head, "Save", self.save_schedule).pack(side="right", padx=4)

        cols = ("day", "start", "end", "type", "title", "course")
        self.tree = ttk.Treeview(
            right, columns=cols, show="headings", selectmode="browse", height=16
        )
        for c, w in zip(cols, (60, 70, 70, 80, 260, 100)):
            self.tree.heading(c, text=c.upper())
            self.tree.column(c, width=w, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 6))
        style = ttk.Style()
        style.configure("Treeview", font=FONT_BASE, rowheight=24)
        style.configure("Treeview.Heading", font=FONT_LABEL)

        editor = tk.Frame(right, bg=PANEL_BG)
        editor.pack(fill="x", padx=10, pady=6)
        # State variables for the editor (day is strict DD/MM/YYYY)
        self.d, self.s, self.e, self.t, self.n, self.c = (
            tk.StringVar(value=DEFAULT_DATE),
            tk.StringVar(value="08:00"),
            tk.StringVar(value="09:00"),
            tk.StringVar(value=TYPES[0]),
            tk.StringVar(),
            tk.StringVar(),
        )
        # Day is a free text entry requiring DD/MM/YYYY
        day_entry = tk.Entry(editor, textvariable=self.d, width=12)
        day_entry.grid(row=0, column=0, padx=3)
        opt_time = lambda var, vals, w=7: tk.OptionMenu(editor, var, *vals)
        o1 = opt_time(self.s, TIME)
        o1.config(width=7, bg="#104572", fg="white")
        o1["menu"].config(bg="#0e3d68", fg="white")
        o1.grid(row=0, column=1, padx=3)
        o2 = opt_time(self.e, TIME)
        o2.config(width=7, bg="#104572", fg="white")
        o2["menu"].config(bg="#0e3d68", fg="white")
        o2.grid(row=0, column=2, padx=3)
        o3 = tk.OptionMenu(editor, self.t, *TYPES)
        o3.config(width=10, bg="#104572", fg="white")
        o3["menu"].config(bg="#0e3d68", fg="white")
        o3.grid(row=0, column=3, padx=3)
        tk.Entry(editor, textvariable=self.n, width=25).grid(row=0, column=4, padx=3)
        tk.Entry(editor, textvariable=self.c, width=10).grid(row=0, column=5, padx=3)
        self.t.trace_add(
            "write", lambda *_: self.c.set("") if self.t.get() == "GENERIC" else None
        )

        btns = tk.Frame(right, bg=PANEL_BG)
        btns.pack(fill="x", padx=10, pady=(0, 10))
        self._btn(btns, "Add/Upd", self.add_update_event).pack(side="left", padx=3)
        self._btn(btns, "Edit", self.edit_selected, bg="#1d62d5").pack(
            side="left", padx=3
        )
        self._btn(btns, "Remove", self.remove_selected, bg="#ff8c00").pack(
            side="left", padx=3
        )
        self._btn(btns, "Clear", self.clear_events, bg=DANGER).pack(side="left", padx=3)
        self._btn(btns, "Reset", self.reset_form, bg="#6c757d").pack(
            side="left", padx=3
        )

        self.refresh_rooms()

    # Create room UI
    def ui_create(self):
        for w in self.body.winfo_children():
            w.destroy()
        inner = tk.Frame(self.body, bg=CONTENT_BG)
        inner.pack(pady=80)
        # Ensure grid columns have space to avoid widget overlap
        try:
            inner.grid_columnconfigure(0, weight=0)
            inner.grid_columnconfigure(1, weight=1)
        except Exception:
            pass
        tk.Label(inner, text="Room name", bg=CONTENT_BG, fg=FG, font=FONT_LABEL).grid(
            row=0, column=0, padx=6, pady=6, sticky="e"
        )
        entry = tk.Entry(inner, width=40)
        entry.grid(row=0, column=1, padx=6, pady=6)
        # Capacity field
        tk.Label(inner, text="Capacity", bg=CONTENT_BG, fg=FG, font=FONT_LABEL).grid(
            row=1, column=0, padx=6, pady=6, sticky="e"
        )
        cap_entry = tk.Entry(inner, width=10)
        cap_entry.insert(0, "30")
        cap_entry.grid(row=1, column=1, padx=6, pady=6, sticky="w")
        # room type selection
        tk.Label(inner, text="Room type", bg=CONTENT_BG, fg=FG, font=FONT_LABEL).grid(
            row=2, column=0, padx=6, pady=6, sticky="e"
        )
        rtype = tk.StringVar(value="class")
        rtopt = tk.OptionMenu(inner, rtype, "class", "study")
        rtopt.config(width=12, bg="#104572", fg="white")
        rtopt.grid(row=2, column=1, padx=6, pady=6, sticky="w")

        def create():
            name = entry.get().strip()
            if not name:
                return messagebox.showerror("Error", "Name required")
            # read capacity and validate (required)
            cap = cap_entry.get().strip()
            if not cap:
                return messagebox.showerror("Error", "Capacity is required")
            try:
                cap_int = int(cap)
                if cap_int <= 0:
                    return messagebox.showerror(
                        "Error", "Capacity must be a positive number"
                    )
            except Exception:
                return messagebox.showerror("Error", "Capacity must be a number")
            r = self.rpc("create_room", name, cap_int)
            if r and r.get("status") == "created":
                # set type if provided
                try:
                    self.rpc("set_room_type", r.get("room_id"), rtype.get())
                except Exception:
                    pass
                messagebox.showinfo("Room", f"Created id={r.get('room_id')}")
                entry.delete(0, "end")
            else:
                messagebox.showerror("Error", r.get("message") if r else "Unknown")

        # Place the Create button on a new row to avoid overlapping the room type selector
        self._btn(inner, "Create", create).grid(
            row=3, column=0, columnspan=2, pady=(12, 0), sticky="ew"
        )
        # ensure layout spacing
        try:
            entry.focus_set()
        except Exception:
            pass

    # Add a simple action to change type of selected room
    def change_room_type(self):
        sel = self.lb.curselection()
        if not sel:
            return
        rid = int(self.lb.get(sel[0]).split("]")[0][1:])
        # Ask new type
        new = messagebox.askquestion("Type", "Set room type to STUDY? (No = CLASS)")
        rtype = "study" if new == "yes" else "class"
        res = self.rpc("set_room_type", rid, rtype)
        if res and res.get("status") == "ok":
            messagebox.showinfo("OK", "Room type updated")
            self.refresh_rooms()
        else:
            messagebox.showerror("Error", res.get("message") if res else "Unknown")

    def update_from_fenix(self):
        sel = self.lb.curselection()
        if not sel:
            return
        rid = int(self.lb.get(sel[0]).split("]")[0][1:])
        # Prompt for Fenix space id
        try:
            fenix_id = simpledialog.askstring(
                "Fenix id", "Enter Fenix space id to import for this room:"
            )
        except Exception:
            # If simpledialog unexpectedly fails, fallback to console input
            try:
                fenix_id = input("Fenix id: ")
            except Exception:
                fenix_id = None
        if not fenix_id:
            return
        try:
            res = proxy.updateRoomFromFenix(rid, str(fenix_id))
        except Exception as e:
            return messagebox.showerror("Error", f"RPC failed: {e}")
        if isinstance(res, dict):
            if res.get("status") == "ok":
                messagebox.showinfo("Fenix Update", "Schedule updated from Fenix")
                self.refresh_rooms()
                self.load_existing()
            else:
                messagebox.showerror(
                    "Fenix Update Error", res.get("message") or str(res)
                )
        else:
            messagebox.showinfo("Fenix Update", str(res))

    # Data helpers
    def refresh_rooms(self):
        res = self.rpc("get_rooms") or []
        self.lb.delete(0, "end")
        for r in res:
            self.lb.insert("end", f"[{r['room_id']}] {r['name']}")
        if res:
            self.lb.selection_set(0)
            self.load_room()

    def load_room(self):
        sel = self.lb.curselection()
        if not sel:
            return
        self.current = int(self.lb.get(sel[0]).split("]")[0][1:])
        self.load_existing()

    def load_existing(self):
        if self.current is None:
            return
        res = self.rpc("get_schedule", self.current)
        if not res or res.get("status") != "ok":
            return self.status.set("Load failed")
        self.events = []
        for row in res["schedule"]:
            base = {
                "id": self.next_id(),
                "day": row["day"],
                "start": row["slot_start"],
                "end": row["slot_end"],
                "type": row["type"],
            }
            if row["type"] == "GENERIC":
                base["title"] = row["name"]
            else:
                base["course"] = {"name": row["name"], "id": row.get("course_id")}
            self.events.append(base)
        self.refresh_tree()
        self.status.set(f"Room {self.current} – {len(self.events)} events")

    # Event operations
    def refresh_tree(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for ev in self.sorted_events():
            title = ev.get("title") or ev["course"]["name"]
            cid = "" if ev["type"] == "GENERIC" else (ev["course"].get("id") or "")
            self.tree.insert(
                "",
                "end",
                iid=str(ev["id"]),
                values=(ev["day"], ev["start"], ev["end"], ev["type"], title, cid),
            )
        self.status.set(f"Events: {len(self.events)}")

    def add_update_event(self):
        nm = self.n.get().strip()
        if not nm:
            return messagebox.showerror("Error", "Name required")
        if self.s.get() >= self.e.get():
            return messagebox.showerror("Error", "End must be after start")
        # Validate day format DD/MM/YYYY
        import re

        if not re.match(r"^\d{2}/\d{2}/\d{4}$", self.d.get().strip()):
            return messagebox.showerror("Error", "Day must be in DD/MM/YYYY format")
        # validate numeric date
        try:
            datetime.strptime(self.d.get().strip(), "%d/%m/%Y")
        except Exception:
            return messagebox.showerror("Error", "Invalid date")
        if self.edit is None:
            base = {
                "id": self.next_id(),
                "day": self.d.get(),
                "start": self.s.get(),
                "end": self.e.get(),
                "type": self.t.get(),
            }
            if self.t.get() == "GENERIC":
                base["title"] = nm
            else:
                base["course"] = {"name": nm, "id": self.c.get().strip() or None}
            self.events.append(base)
        else:
            ev = next(e for e in self.events if e["id"] == self.edit)
            ev.update(
                {
                    "day": self.d.get(),
                    "start": self.s.get(),
                    "end": self.e.get(),
                    "type": self.t.get(),
                }
            )
            if self.t.get() == "GENERIC":
                ev.pop("course", None)
                ev["title"] = nm
            else:
                ev.pop("title", None)
                ev["course"] = {"name": nm, "id": self.c.get().strip() or None}
            self.edit = None
        self.reset_form()
        self.refresh_tree()

    def edit_selected(self):
        sel = self.tree.selection()
        if not sel:
            return
        ev = next(e for e in self.events if str(e["id"]) == sel[0])
        self.edit = ev["id"]
        self.d.set(ev["day"])
        self.s.set(ev["start"])
        self.e.set(ev["end"])
        self.t.set(ev["type"])
        if ev["type"] == "GENERIC":
            self.n.set(ev["title"])
            self.c.set("")
        else:
            self.n.set(ev["course"]["name"])
            self.c.set(ev["course"].get("id") or "")

    def remove_selected(self):
        sel = self.tree.selection()
        if not sel:
            return
        self.events = [e for e in self.events if str(e["id"]) != sel[0]]
        self.refresh_tree()
        self.reset_form()
        self.edit = None

    def clear_events(self):
        if messagebox.askyesno("Confirm", "Clear all events?"):
            self.events.clear()
            self.refresh_tree()
            self.reset_form()
            self.edit = None

    def save_schedule(self):
        if self.current is None:
            return messagebox.showerror("Error", "Select a room first")
        payload = []
        for e in self.sorted_events():
            if e["type"] == "GENERIC":
                payload.append(
                    {
                        "day": e["day"],
                        "start": e["start"],
                        "end": e["end"],
                        "type": e["type"],
                        "title": e["title"],
                    }
                )
            else:
                payload.append(
                    {
                        "day": e["day"],
                        "start": e["start"],
                        "end": e["end"],
                        "type": e["type"],
                        "course": {
                            "name": e["course"]["name"],
                            "id": e["course"].get("id"),
                        },
                    }
                )
        r = self.rpc("update_schedule", self.current, payload)
        if r and r.get("status") == "ok":
            messagebox.showinfo("Saved", "Schedule updated")
        else:
            messagebox.showerror("Error", r.get("message") if r else "Unknown")


if __name__ == "__main__":
    App().mainloop()
