import multiprocessing
import os
import sys

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from nicegui import app, ui
from core import config, discord
from ui.orchestrator import LauncherGUI

"""
=== APPLICATION ENTRY POINT ===
"""
if __name__ in {"__main__", "__mp_main__"}:
    multiprocessing.freeze_support()
    config.init_config()
    discord.start_discord_presence()

    LauncherGUI()
    app.native.window_args["min_size"] = (1000, 550)
    ui.run(title="Kanoite Launcher", native=True, window_size=(1000, 550), reload=False, uvicorn_logging_level='critical')
