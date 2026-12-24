import tkinter as tk
from tkinter import messagebox
from xmlrpc import client

proxy = client.ServerProxy("http://127.0.0.1:8001/api")

# -----------------------------
# Constants for all strings
# -----------------------------
APP_TITLE = "Food Admin App"
WINDOW_WIDTH = 600
WINDOW_HEIGHT = 500
BG_COLOR = "#ce790a"
CONTENT_BG_COLOR = "#486e01"

# Button labels
BTN_CREATE_RESTAURANT = "Create Restaurant"
BTN_MY_RESTAURANTS = "My Restaurants"
BTN_UPDATE_MENU = "Update Menu"
BTN_SHOW_REVIEWS = "Show Reviews"
BTN_EXIT = "Exit"
BTN_CREATE = "Create"
BTN_UPDATE = "Update Menu"
BTN_SHOW = "Show Reviews"

# Labels
LABEL_ENTER_NAME = "Enter restaurant name:"
LABEL_RESTAURANT_ID = "Restaurant room_id:"
LABEL_MENU_ITEMS = "Enter menu items (one per line):"

# Messages
MSG_INPUT_ERROR = "Input Error"
MSG_INVALID_ROOM_ID = "Invalid room_id."
MSG_RESTAURANT_EMPTY = "Restaurant name cannot be empty."
MSG_NO_MENU_ITEMS = "No menu items entered. Menu not updated."
MSG_MENU_UPDATED = "Menu updated successfully!"
MSG_SUCCESS = "Success"
MSG_ERROR = "Error"
MSG_NO_RESTAURANTS = "No restaurants found."
MSG_NO_REVIEWS = "No reviews for this restaurant."


class FoodAdminApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.configure(bg=BG_COLOR)

        # Title
        tk.Label(self, text=APP_TITLE, font=("Arial", 18, "bold"), bg=BG_COLOR).pack(
            pady=10
        )

        # Main button frame (centered)
        self.button_frame = tk.Frame(self, bg=BG_COLOR)
        self.button_frame.pack(pady=5)

        # Place buttons in a 2x2 grid and center
        tk.Button(
            self.button_frame,
            text=BTN_CREATE_RESTAURANT,
            width=20,
            command=self.create_restaurant,
        ).grid(row=0, column=0, padx=10, pady=5)
        tk.Button(
            self.button_frame,
            text=BTN_MY_RESTAURANTS,
            width=20,
            command=self.show_restaurants,
        ).grid(row=0, column=1, padx=10, pady=5)
        tk.Button(
            self.button_frame,
            text=BTN_UPDATE_MENU,
            width=20,
            command=self.show_menu_input,
        ).grid(row=1, column=0, padx=10, pady=5)
        tk.Button(
            self.button_frame,
            text=BTN_SHOW_REVIEWS,
            width=20,
            command=self.show_reviews_input,
        ).grid(row=1, column=1, padx=10, pady=5)
        tk.Button(self.button_frame, text=BTN_EXIT, width=20, command=self.quit).grid(
            row=2, column=0, columnspan=2, pady=10
        )

        # Content frame (dynamic content like menus/reviews)
        self.content_frame = tk.Frame(self, bg=CONTENT_BG_COLOR, relief="groove", bd=2)
        self.content_frame.pack(padx=20, pady=10, fill="both", expand=True)

    def clear_content_frame(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

    # --- Create Restaurant ---
    def create_restaurant(self):
        self.clear_content_frame()
        tk.Label(self.content_frame, text=LABEL_ENTER_NAME, bg=CONTENT_BG_COLOR).pack(
            pady=5
        )
        name_entry = tk.Entry(self.content_frame, width=40)
        name_entry.pack(pady=5)
        tk.Button(
            self.content_frame,
            text=BTN_CREATE,
            command=lambda: self.create_restaurant_action(name_entry.get()),
        ).pack(pady=5)

    def create_restaurant_action(self, name):
        if not name:
            messagebox.showwarning(MSG_INPUT_ERROR, MSG_RESTAURANT_EMPTY)
            return
        try:
            result = proxy.create_restaurant(name)
        except Exception as e:
            messagebox.showerror(MSG_ERROR, f"RPC error: {e}")
            return
        if isinstance(result, dict) and result.get("status") == "created":
            messagebox.showinfo(
                MSG_SUCCESS, f"Restaurant created with room_id {result['room_id']}"
            )
        else:
            messagebox.showerror(MSG_ERROR, result.get("message", str(result)))

    # --- Show Restaurants ---
    def show_restaurants(self):
        self.clear_content_frame()
        try:
            restaurants = proxy.get_restaurants()
        except Exception as e:
            messagebox.showerror(MSG_ERROR, f"RPC error: {e}")
            return
        if not restaurants:
            tk.Label(
                self.content_frame, text=MSG_NO_RESTAURANTS, bg=CONTENT_BG_COLOR
            ).pack(pady=5)
            return
        for r in restaurants:
            tk.Label(
                self.content_frame,
                text=f"[{r['room_id']}] {r['name']}",
                bg=CONTENT_BG_COLOR,
                anchor="w",
            ).pack(fill="x", padx=10, pady=2)

    # --- Update Menu ---
    def show_menu_input(self):
        self.clear_content_frame()
        tk.Label(
            self.content_frame, text=LABEL_RESTAURANT_ID, bg=CONTENT_BG_COLOR
        ).pack(pady=5)
        room_entry = tk.Entry(self.content_frame, width=20)
        room_entry.pack(pady=5)

        tk.Label(self.content_frame, text=LABEL_MENU_ITEMS, bg=CONTENT_BG_COLOR).pack(
            pady=5
        )
        menu_text = tk.Text(self.content_frame, width=50, height=10)
        menu_text.pack(pady=5)

        tk.Button(
            self.content_frame,
            text=BTN_UPDATE,
            command=lambda: self.update_menu_action(
                room_entry.get(), menu_text.get("1.0", "end").splitlines()
            ),
        ).pack(pady=5)

    def update_menu_action(self, room_id, items):
        try:
            room_id = int(room_id)
        except ValueError:
            messagebox.showwarning(MSG_INPUT_ERROR, MSG_INVALID_ROOM_ID)
            return
        items = [item for item in items if item.strip()]
        if not items:
            messagebox.showinfo(MSG_INPUT_ERROR, MSG_NO_MENU_ITEMS)
            return
        try:
            result = proxy.update_menu(room_id, items)
        except Exception as e:
            messagebox.showerror(MSG_ERROR, f"RPC error: {e}")
            return
        if isinstance(result, dict) and result.get("status") == "ok":
            messagebox.showinfo(MSG_SUCCESS, MSG_MENU_UPDATED)
        else:
            messagebox.showerror(MSG_ERROR, result.get("message", str(result)))

    # --- Show Reviews ---
    def show_reviews_input(self):
        self.clear_content_frame()
        tk.Label(
            self.content_frame, text=LABEL_RESTAURANT_ID, bg=CONTENT_BG_COLOR
        ).pack(pady=5)
        room_entry = tk.Entry(self.content_frame, width=20)
        room_entry.pack(pady=5)
        tk.Button(
            self.content_frame,
            text=BTN_SHOW,
            command=lambda: self.show_reviews_action(room_entry.get()),
        ).pack(pady=5)

    def show_reviews_action(self, room_id):
        try:
            room_id = int(room_id)
        except ValueError:
            messagebox.showwarning(MSG_INPUT_ERROR, MSG_INVALID_ROOM_ID)
            return
        try:
            result = proxy.get_reviews(room_id)
        except Exception as e:
            messagebox.showerror(MSG_ERROR, f"RPC error: {e}")
            return
        self.clear_content_frame()
        if result["status"] != "ok":
            messagebox.showerror(MSG_ERROR, result.get("message", "Unknown error"))
            return
        reviews = result["reviews"]
        if not reviews:
            tk.Label(self.content_frame, text=MSG_NO_REVIEWS, bg=CONTENT_BG_COLOR).pack(
                pady=5
            )
        else:
            for r in reviews:
                rating_raw = r.get("rating")
                try:
                    rating_num = int(rating_raw) if rating_raw is not None else None
                except Exception:
                    rating_num = None
                prefix = f"{rating_num}/5 stars " if rating_num is not None else ""
                tk.Label(
                    self.content_frame,
                    text=f"{prefix}[{r['timestamp']}] ({r['user_id']}): {r['review']}",
                    bg=CONTENT_BG_COLOR,
                    anchor="w",
                    justify="left",
                    wraplength=550,
                ).pack(fill="x", padx=10, pady=2)


if __name__ == "__main__":
    app = FoodAdminApp()
    app.mainloop()
