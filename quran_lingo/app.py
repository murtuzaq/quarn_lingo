import time
import tkinter as tk

from quran_lingo.core.controller import AppController
from quran_lingo.progress import DATABASE_PATH, ProfileStore
from quran_lingo.quran.repository import load_sentences, load_spotlight, load_words
from quran_lingo.render.tk.renderer import TkRenderer


class App:
    def __init__(self, database_path=DATABASE_PATH, clock=time.monotonic):
        self.root = tk.Tk()
        self.renderer = TkRenderer(self.root)
        self.store = ProfileStore(database_path)
        self.controller = AppController(self.renderer, self.store, load_words(), load_sentences(), load_spotlight(), clock)
        self.renderer.dispatch = self.controller.dispatch
        self.controller.start()

    def run(self):
        self.root.mainloop()
        self.store.close()


def run():
    App().run()
