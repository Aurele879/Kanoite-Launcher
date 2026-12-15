import threading
import time
from pypresence import Presence

"""
=== DISCORD RICH PRESENCE ===
"""
presence = Presence("1495473776043757819")


def discord_presence_worker():
    """ Set up and maintain connection with the Discord Rich Presence API """
    try:
        presence.connect()
        presence.update(
            state="Idle",
            large_text="Kanoite Launcher",
            small_image="block"
        )
        while True:
            time.sleep(15)
    except Exception:
        pass


def start_discord_presence():
    """ Start Discord Rich Presence worker in a daemon thread """
    discord_thread = threading.Thread(target=discord_presence_worker, daemon=True)
    discord_thread.start()


def update_discord_presence(state):
    """ Update current user activity on Discord """
    try:
        presence.update(state=state)
    except Exception:
        pass
