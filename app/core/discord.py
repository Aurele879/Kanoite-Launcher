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
    """ Maintain an optional connection with Discord Rich Presence and publish state updates """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    presence = None
    connected = False

    def try_update(state):
        nonlocal presence, connected
        if not connected:
            try:
                presence = Presence(_CLIENT_ID, loop=loop)
                presence.connect()
                connected = True
            except Exception:
                connected = False
                return

        try:
            presence.update(
                state=state,
                large_text="Kanoite Launcher",
                small_image="block",
            )
        except Exception:
            connected = False

    try:
        try_update("Idle")
        while True:
            state = _state_queue.get()
            while not _state_queue.empty():
                try:
                    state = _state_queue.get_nowait()
                except queue.Empty:
                    break
            try_update(state)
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
    """ Enqueue a user activity update for Discord Rich Presence """
    _state_queue.put(state)
