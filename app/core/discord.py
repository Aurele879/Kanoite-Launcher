import asyncio
import queue
import threading
from pypresence import Presence

"""
=== DISCORD RICH PRESENCE ===
"""
_CLIENT_ID = "1495473776043757819"
_state_queue = queue.Queue()


def discord_presence_worker():
    """ Set up and maintain connection with the Discord Rich Presence API """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    presence = Presence(_CLIENT_ID, loop=loop)
    try:
        presence.connect()
        presence.update(
            state="Idle",
            large_text="Kanoite Launcher",
            small_image="block"
        )
        while True:
            state = _state_queue.get()
            presence.update(state=state)
    except Exception:
        pass
    finally:
        try:
            loop.close()
        except Exception:
            pass


def start_discord_presence():
    """ Start Discord Rich Presence worker in a daemon thread """
    discord_thread = threading.Thread(target=discord_presence_worker, daemon=True)
    discord_thread.start()


def update_discord_presence(state):
    """ Update current user activity on Discord """
    _state_queue.put(state)
