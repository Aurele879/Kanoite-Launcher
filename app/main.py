import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from nicegui import ui
from core import config, discord
from ui.controller import LauncherGUI

"""
=== APPLICATION ENTRY POINT ===
"""
if __name__ in {"__main__", "__mp_main__"}:
    config.init_config()
    discord.start_discord_presence()

    LauncherGUI()
    ui.run(title="Kanoite Launcher", native=True, window_size=(1000, 550), reload=False)
