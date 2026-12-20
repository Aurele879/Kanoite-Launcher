import configparser
import os

"""
=== CONFIGURATION MANAGEMENT ===
"""
CONFIG_FILE = "data/config.ini"
DEFAULT_GUI_CONFIG = {
    "last_used_profile": "none",
    "ram_allocation": "2",
    "demo_mode": "false",
    "custom_java_path": "",
    "integrated_profile": "true",
}
config = configparser.ConfigParser()


def init_config():
    """ Initialize data directories and load or create configuration file """
    os.makedirs("data", exist_ok=True)
    os.makedirs("game", exist_ok=True)

    if not os.path.exists(CONFIG_FILE):
        config["GUI"] = DEFAULT_GUI_CONFIG.copy()
        save_config()
        return

    try:
        config.read(CONFIG_FILE, encoding="utf-8")
    except configparser.Error:
        config.clear()

    if not config.has_section("GUI"):
        config.add_section("GUI")

    updated = False
    for key, default_value in DEFAULT_GUI_CONFIG.items():
        if not config.has_option("GUI", key):
            config.set("GUI", key, default_value)
            updated = True
    if updated:
        save_config()


def save_config():
    """ Write current configuration values to disk """
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as configfile:
        config.write(configfile)


def _get_bool(option, fallback):
    """ Safely read a boolean option from the GUI configuration section """
    try:
        return config.getboolean("GUI", option, fallback=fallback)
    except ValueError:
        return fallback


def _set_bool(option, enabled):
    """ Save a boolean option in the GUI configuration section """
    if not config.has_section("GUI"):
        config.add_section("GUI")
    config.set("GUI", option, str(bool(enabled)).lower())
    save_config()


def get_ram():
    """ Retrieve allocated RAM in gigabytes as a validated positive integer string """
    raw_value = config.get("GUI", "ram_allocation", fallback="2").strip()
    try:
        ram_gb = int(raw_value)
        if ram_gb >= 1:
            return str(ram_gb)
    except ValueError:
        pass
    return DEFAULT_GUI_CONFIG["ram_allocation"]


def get_demo_mode():
    """ Retrieve whether demo mode is enabled """
    return _get_bool("demo_mode", False)


def set_demo_mode(enabled):
    """ Save demo mode setting to configuration """
    _set_bool("demo_mode", enabled)


def get_custom_java_path():
    """ Retrieve custom Java executable path stripped of quotes and whitespace """
    raw_path = config.get("GUI", "custom_java_path", fallback="")
    return raw_path.strip().strip('"').strip("'")


def set_custom_java_path(path):
    """ Save custom Java executable path to configuration """
    if not config.has_section("GUI"):
        config.add_section("GUI")
    cleaned_path = str(path or "").strip().strip('"').strip("'")
    config.set("GUI", "custom_java_path", cleaned_path)
    save_config()


def get_last_used_profile():
    """ Retrieve the last used profile name from configuration """
    return config.get("GUI", "last_used_profile", fallback="none")


def set_last_used_profile(profile_name):
    """ Save the currently selected profile name in configuration """
    if not config.has_section("GUI"):
        config.add_section("GUI")
    config.set("GUI", "last_used_profile", str(profile_name or "none"))
    save_config()


def get_integrated_profile():
    """ Retrieve whether the integrated modpack profile is enabled """
    return _get_bool("integrated_profile", True)


def set_integrated_profile(enabled):
    """ Save integrated profile setting to configuration """
    _set_bool("integrated_profile", enabled)
