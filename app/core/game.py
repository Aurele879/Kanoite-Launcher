import os
import subprocess
import time
import uuid
import minecraft_launcher_lib
from core import auth, config

"""
=== MINECRAFT GAME LAUNCH AND VERSIONS ===
"""
def get_options(account=None):
    """ Generate launch options including username, UUID, token, RAM, and custom settings """
    if account is None:
        account = auth.load_account()

    if account:
        player_name = account.get("name", "Player")
        player_uuid = account.get("id", str(uuid.uuid4()))
        player_token = account.get("access_token", "")
    else:
        player_name = "Player"
        player_uuid = str(uuid.uuid4())
        player_token = ""

    ram = config.get_ram()
    options = {
        "username": player_name,
        "uuid": player_uuid,
        "token": player_token,
        "jvmArguments": [f"-Xmx{ram}G", f"-Xms{ram}G"],
        "launcherName": "Kanoite Launcher",
        "launcherVersion": "2.0"
    }
    if config.get_demo_mode():
        options["demo"] = True
    custom_java_path = config.get_custom_java_path().strip()
    if custom_java_path:
        options["executablePath"] = custom_java_path
    return options


def get_available_versions():
    """ Retrieve all official release versions from Mojang servers """
    version_list = []
    try:
        for version in minecraft_launcher_lib.utils.get_version_list():
            if version["type"] == "release":
                version_list.append(version["id"])
    except Exception:
        pass
    return version_list


def get_installed_and_available_versions(selected_profile):
    """ Retrieve installed versions and official releases for a profile """
    version_list = []
    try:
        for version in minecraft_launcher_lib.utils.get_available_versions(selected_profile.profile_directory):
            if version["type"] in ["release", "forge", "neoforge", "fabric"]:
                version_list.append(version["id"])
    except Exception:
        pass
    return version_list

 

def install_modloader(profile, name):
    """ Install the requested modloader (forge, fabric, neoforge) for a profile """
    profile_dir = os.path.abspath(profile.profile_directory)
    os.makedirs(profile_dir, exist_ok=True)

    mod_loader = minecraft_launcher_lib.mod_loader.get_mod_loader(name.lower())
    loader_version = mod_loader.get_latest_loader_version(profile.version)
    installed_version_id = mod_loader.get_installed_version(profile.version, loader_version)

    installed_ids = {
        v["id"] for v in minecraft_launcher_lib.utils.get_installed_versions(profile_dir)
    }
    if installed_version_id not in installed_ids:
        mod_loader.install(profile.version, profile_dir, loader_version=loader_version)

    return installed_version_id


def install_and_launch_game(profile):
    """ Download missing Minecraft game files and spawn the game process """
    is_version_installed = False
    for installed_version in minecraft_launcher_lib.utils.get_installed_versions(profile.profile_directory):
        if installed_version["id"] == profile.version:
            is_version_installed = True
            break

    if not is_version_installed:
        minecraft_launcher_lib.install.install_minecraft_version(profile.version, profile.profile_directory)

    command = minecraft_launcher_lib.command.get_minecraft_command(
        profile.version,
        profile.profile_directory,
        profile.options
    )
    return subprocess.Popen(
        command,
        creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    )


def wait_minecraft_process(process):
    """ Wait for the Minecraft process to exit """
    process.wait()
    time.sleep(1)
