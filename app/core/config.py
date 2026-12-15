import configparser
import os

"""
=== CONFIGURATION MANAGEMENT ===
"""
CONFIG_FILE = "data/config.ini"
config = configparser.ConfigParser()


def init_config():
    """ Initialize data directories and load or create configuration file """
    if not os.path.exists("data"):
        os.mkdir("data")
    if not os.path.exists("game"):
        os.mkdir("game")

    if not os.path.exists(CONFIG_FILE):
        config["GUI"] = {
            "last_used_profile": "none",
            "ram_allocation": "2",
            "demo_mode": "false",
            "custom_java_path": "",
            "integrated_profile": "true"
        }
        save_config()
    else:
        config.read(CONFIG_FILE)
        if not config.has_section("GUI"):
            config.add_section("GUI")


def save_config():
    """ Write current configuration values to disk """
    with open(CONFIG_FILE, "w") as configfile:
        config.write(configfile)


def get_ram():
    """ Retrieve allocated RAM in gigabytes """
    return config.get("GUI", "ram_allocation", fallback="2")


def get_demo_mode():
    """ Retrieve whether demo mode is enabled """
    return config.getboolean("GUI", "demo_mode", fallback=False)


def set_demo_mode(enabled):
    """ Save demo mode setting to configuration """
    config.set("GUI", "demo_mode", str(bool(enabled)).lower())
    save_config()


def get_custom_java_path():
    """ Retrieve custom Java executable path """
    return config.get("GUI", "custom_java_path", fallback="")


def set_custom_java_path(path):
    """ Save custom Java executable path to configuration """
    config.set("GUI", "custom_java_path", str(path or ""))
    save_config()


def get_last_used_profile():
    """ Retrieve the last used profile name from configuration """
    return config.get("GUI", "last_used_profile", fallback="none")


def set_last_used_profile(profile_name):
    """ Save the currently selected profile name in configuration """
    config.set("GUI", "last_used_profile", profile_name)
    save_config()


def get_integrated_profile():
    """ Retrieve whether the integrated modpack profile is enabled """
    return config.getboolean("GUI", "integrated_profile", fallback=True)


def set_integrated_profile(enabled):
    """ Save integrated profile setting to configuration """
    config.set("GUI", "integrated_profile", str(bool(enabled)).lower())
    save_config()
