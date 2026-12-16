import os
import subprocess
import uuid
import minecraft_launcher_lib
from core import auth, config, profile

"""
=== INTEGRATED MODPACK CONFIGURATION ===
"""
INTEGRATED_DIR = os.path.abspath("integrated_game")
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


def install_mrpack(mrpack_path):
    """ Install a .mrpack modpack into the integrated game directory """
    os.makedirs(INTEGRATED_DIR, exist_ok=True)
    minecraft_launcher_lib.mrpack.install_mrpack(mrpack_path, INTEGRATED_DIR)


def install_and_launch_integrated(account=None):
    """ Install Minecraft with Fabric if missing and launch the integrated modpack """
    os.makedirs(INTEGRATED_DIR, exist_ok=True)

    profile.create_dummy_launcher_config(INTEGRATED_DIR, MC_VERSION)

    fabric = minecraft_launcher_lib.mod_loader.get_mod_loader(MOD_LOADER)
    loader_version = fabric.get_latest_loader_version(MC_VERSION)
    installed_version_id = fabric.get_installed_version(MC_VERSION, loader_version)

    version_dir = os.path.join(INTEGRATED_DIR, "versions", installed_version_id)
    if not os.path.exists(version_dir):
        minecraft_launcher_lib.install.install_minecraft_version(MC_VERSION, INTEGRATED_DIR)
        fabric.install(MC_VERSION, INTEGRATED_DIR, loader_version=loader_version)

        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        install_mrpack(os.path.join(app_dir, "assets", "integrated.mrpack"))
    

    options = get_options(account)
    command = minecraft_launcher_lib.command.get_minecraft_command(
        installed_version_id,
        INTEGRATED_DIR,
        options
    )
    return subprocess.Popen(
        command,
        creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    )



