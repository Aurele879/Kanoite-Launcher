import json
import os
import shutil
import zipfile
import requests
import minecraft_launcher_lib
from core import game, profile

"""
=== INTEGRATED MODPACK CONFIGURATION ===
"""
INTEGRATED_DIR = os.path.abspath("integrated_game")
MC_VERSION = "26.3"
MOD_LOADER = "fabric"
MRPACK_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets",
    "integrated.mrpack",
)


"""
=== INTEGRATED MODPACK LAUNCH ===
"""
def _read_mrpack_dependencies(mrpack_path):
    """ Read Minecraft and modloader dependency versions offline from the bundled .mrpack archive """
    if not os.path.isfile(mrpack_path):
        raise FileNotFoundError(f"Integrated modpack archive is missing: '{mrpack_path}'.")
    with zipfile.ZipFile(mrpack_path, "r") as archive:
        with archive.open("modrinth.index.json", "r") as index_file:
            index_data = json.load(index_file)
    return index_data.get("dependencies", {})


def _is_integrated_modpack_ready(launch_version_id):
    """ Check offline whether the integrated modpack version and mods folder are properly installed """
    if not game.is_version_installed_properly(INTEGRATED_DIR, launch_version_id):
        return False
    mods_dir = os.path.join(INTEGRATED_DIR, "mods")
    if not os.path.isdir(mods_dir):
        return False
    try:
        return any(name.endswith(".jar") for name in os.listdir(mods_dir))
    except OSError:
        return False


def install_mrpack(mrpack_path, skip_dependencies=False):
    """ Install a .mrpack modpack into the integrated game directory """
    os.makedirs(INTEGRATED_DIR, exist_ok=True)
    minecraft_launcher_lib.mrpack.install_mrpack(
        mrpack_path,
        INTEGRATED_DIR,
        mrpack_install_options={"skipDependenciesInstall": skip_dependencies},
    )


def install_and_launch_integrated(account=None):
    """ Install Minecraft, Fabric, and the bundled .mrpack if missing, then launch offline or online """
    os.makedirs(INTEGRATED_DIR, exist_ok=True)

    dependencies = _read_mrpack_dependencies(MRPACK_PATH)
    mc_version = dependencies.get("minecraft", MC_VERSION)
    fabric_loader_version = dependencies.get("fabric-loader")
    installed_version_id = minecraft_launcher_lib.mrpack.get_mrpack_launch_version(MRPACK_PATH)

    profile.create_dummy_launcher_config(INTEGRATED_DIR, mc_version)

    if not _is_integrated_modpack_ready(installed_version_id):
        target_version_dir = os.path.join(INTEGRATED_DIR, "versions", installed_version_id)
        try:
            if not game.is_version_installed_properly(INTEGRATED_DIR, mc_version):
                minecraft_launcher_lib.install.install_minecraft_version(mc_version, INTEGRATED_DIR)

            if fabric_loader_version and not game.is_version_installed_properly(INTEGRATED_DIR, installed_version_id):
                if os.path.exists(target_version_dir):
                    shutil.rmtree(target_version_dir, ignore_errors=True)
                java_executable = game.resolve_java_executable(INTEGRATED_DIR, mc_version)
                fabric = minecraft_launcher_lib.mod_loader.get_mod_loader(MOD_LOADER)
                fabric.install(
                    mc_version,
                    INTEGRATED_DIR,
                    loader_version=fabric_loader_version,
                    java=java_executable,
                )

            install_mrpack(MRPACK_PATH, skip_dependencies=True)
        except requests.RequestException as error:
            if not game.is_version_installed_properly(INTEGRATED_DIR, installed_version_id):
                shutil.rmtree(target_version_dir, ignore_errors=True)
            raise ConnectionError(
                "Internet connection required to download the Integrated Modpack for the first time."
            ) from error

        if not _is_integrated_modpack_ready(installed_version_id):
            raise RuntimeError("Integrated Modpack installation is incomplete or corrupted.")

    options = game.get_options(account, game_directory=INTEGRATED_DIR)
    return game.spawn_minecraft_process(installed_version_id, INTEGRATED_DIR, options)
