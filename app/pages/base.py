import tkinter as tk
from ..theme import C


class Page(tk.Frame):
    """Base class of every page. `title`/`subtitle` are shown in the top bar."""
    title = ""
    subtitle = ""

    def __init__(self, app):
        super().__init__(app.container, bg=C["bg"])
        self.app = app
        self.store = app.store

    def on_show(self):
        """Called every time the page becomes visible."""

    def on_key(self, event):
        """Optional key handler (only called while the page is visible)."""