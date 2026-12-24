"""Play Keycap Gambit by itself, for recording a demo.

It runs the real game (nothing is faked: same rules, same scoring) and presses the keys a player
would press. Run it from a clone of keycap-gambit:

    PYTHONPATH=. KG_SAVE=/tmp/demo.json python path/to/keycap_autoplay.py --seed 7 --mute --lang en
"""

import curses
import random
import sys
import time

from keycap_gambit import app as game

WPM = 125
rng = random.Random(3)


class Autoplay:
    """Wraps the curses screen: when the player is idle, it types."""

    def __init__(self, scr, owner):
        self.scr, self.owner = scr, owner
        self.next_at = time.monotonic() + 1.5
        self.seen = None
        self.shop_plan = None

    def __getattr__(self, name):
        return getattr(self.scr, name)

    def get_wch(self):
        try:
            return self.scr.get_wch()
        except curses.error:
            now = time.monotonic()
            if now < self.next_at:
                raise
            key, wait = self.decide()
            self.next_at = now + wait
            if key is None:
                raise
            return key

    def decide(self):
        screen = self.owner.screen
        name = type(screen).__name__
        if screen is not self.seen:
            self.seen = screen
            self.shop_plan = None
            pause = {"MenuScreen": 1.1, "KeyboardSelectScreen": 1.0, "BlindSelectScreen": 1.3}
            return None, pause.get(name, 0.5)
        if name == "PlayScreen":
            return self.play(screen)
        if name == "ShopScreen":
            return self.shop(screen)
        if name == "KeyboardSelectScreen":
            return "\n", 1.0
        if name == "CashOutScreen":
            ready = screen.shown > len(screen.lines)
            return ("\n", 0.8) if ready else (None, 0.7)
        return "\n", 1.0

    def play(self, screen):
        if screen.state in ("ready", "typing"):
            session = screen.session
            pause = 60 / (WPM * 5) * rng.uniform(0.65, 1.4)
            return self.next_char(session), pause
        if screen.state == "result":
            return "\n", 0.8
        return None, 0.25

    @staticmethod
    def next_char(session):
        word = session.words[session.idx]
        typed = session.typed[session.idx]
        return word[len(typed)] if len(typed) < len(word) else " "

    def shop(self, screen):
        run, items = self.owner.run, screen.shop.items
        if screen.installing is not None:
            return "e", 1.6
        if self.shop_plan is None:
            can = [
                i for i, it in enumerate(items) if not it.get("sold") and it["price"] <= run.money
            ]
            self.shop_plan = can[:1]
            return None, 1.1
        goal = self.shop_plan[0] if self.shop_plan else len(items) + 1
        if screen.col != goal:
            return curses.KEY_RIGHT, 0.4
        if self.shop_plan:
            self.shop_plan = []
            return "\n", 1.1
        return "\n", 1.0


original = game.App.__init__


def patched(self, scr, args):
    original(self, scr, args)
    self.scr = Autoplay(self.scr, self)


game.App.__init__ = patched
sys.exit(game.main())
