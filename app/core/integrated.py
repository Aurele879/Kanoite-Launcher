import os
import subprocess
import uuid
import minecraft_launcher_lib
from core import auth, config

"""
=== INTEGRATED MODPACK CONFIGURATION ===
"""
INTEGRATED_DIR = "integrated_game"
MC_VERSION = "26.3"
MOD_LOADER = "fabric"


"""
=== INTEGRATED MODPACK LAUNCH ===
"""
def get_options(account=None):
    """ Generate launch options for the integrated modpack """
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


def get_installed_fabric_version():
    """ Return the installed Fabric version ID matching MC_VERSION if present """
    if not os.path.exists(INTEGRATED_DIR):
        return None
    for installed in minecraft_launcher_lib.utils.get_installed_versions(INTEGRATED_DIR):
        version_id = installed.get("id", "")
        if "fabric" in version_id.lower() and MC_VERSION in version_id:
            return version_id
    return None


def install_and_launch_integrated(account=None):
    """ Install Minecraft 26.3 with Fabric if missing and launch the integrated modpack """
    os.makedirs(INTEGRATED_DIR, exist_ok=True)

    fabric_version_id = get_installed_fabric_version()
    if fabric_version_id is None:
        modloader = minecraft_launcher_lib.mod_loader.get_mod_loader(MOD_LOADER)
        fabric_version_id = modloader.install(MC_VERSION, INTEGRATED_DIR)

    options = get_options(account)
    command = minecraft_launcher_lib.command.get_minecraft_command(
        fabric_version_id,
        INTEGRATED_DIR,
        options
    )
    return subprocess.Popen(
        command,
        creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    )
