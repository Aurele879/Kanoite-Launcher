from collections import deque
import json
import os
import shutil
import subprocess
import time
import uuid
import requests
import minecraft_launcher_lib
from minecraft_launcher_lib._helper import inherit_json
from core import auth, config, profile

"""
=== MINECRAFT GAME LAUNCH AND VERSIONS ===
"""
MODLOADER_KEYWORDS = ("forge", "neoforge", "fabric", "quilt", "optifine", "liteloader")


def resolve_custom_java_path():
    """ Validate and return the user-configured Java executable path, or None if unset """
    custom_java_path = config.get_custom_java_path()
    if not custom_java_path:
        return None

    if os.path.isdir(custom_java_path):
        for binary_name in ("java.exe", "javaw.exe", "java"):
            candidate = os.path.join(custom_java_path, "bin", binary_name)
            if os.path.isfile(candidate):
                return os.path.abspath(candidate)

    if os.path.isfile(custom_java_path):
        return os.path.abspath(custom_java_path)

    raise FileNotFoundError(
        f"Custom Java executable not found: '{custom_java_path}'. Check your Settings."
    )


def resolve_java_executable(minecraft_directory, version_id=None):
    """ Find a valid Java executable using custom path, bundled Mojang runtime, or system PATH """
    custom_java = resolve_custom_java_path()
    if custom_java:
        return custom_java

    abs_dir = os.path.abspath(minecraft_directory)
    if version_id:
        version_json = os.path.join(abs_dir, "versions", version_id, f"{version_id}.json")
        if os.path.isfile(version_json):
            try:
                with open(version_json, "r", encoding="utf-8") as file:
                    data = json.load(file)
                if "inheritsFrom" in data:
                    data = inherit_json(data, abs_dir)
                component = data.get("javaVersion", {}).get("component")
                if component:
                    bundled_java = minecraft_launcher_lib.runtime.get_executable_path(component, abs_dir)
                    if bundled_java and os.path.isfile(bundled_java):
                        return os.path.abspath(bundled_java)
            except Exception:
                pass

    system_java = shutil.which("java")
    if system_java:
        return system_java

    raise FileNotFoundError(
        "No Java installation found. Launch a vanilla version first or set a Custom Java Path in Settings."
    )


def get_options(account=None, game_directory=None):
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
        "launcherVersion": "3.0",
    }
    if game_directory:
        options["gameDirectory"] = os.path.abspath(game_directory)
    if config.get_demo_mode():
        options["demo"] = True

    custom_java = resolve_custom_java_path()
    if custom_java:
        options["executablePath"] = custom_java

    return options


def is_modded_version(version_id, minecraft_directory=None):
    """ Return True if version_id already corresponds to a modloader or derived version """
    if not version_id:
        return False

    lowered = version_id.lower()
    if any(keyword in lowered for keyword in MODLOADER_KEYWORDS):
        return True

    if minecraft_directory:
        version_json = os.path.join(minecraft_directory, "versions", version_id, f"{version_id}.json")
        if os.path.isfile(version_json):
            try:
                with open(version_json, "r", encoding="utf-8") as file:
                    data = json.load(file)
                if "inheritsFrom" in data:
                    return True
                main_class = data.get("mainClass", "")
                if main_class and main_class not in (
                    "net.minecraft.client.main.Main",
                    "net.minecraft.launchwrapper.Launch",
                ):
                    return True
            except Exception:
                pass

    return False


def is_version_installed_properly(minecraft_directory, version_id):
    """ Verify that a version JSON, inherited parent, client JAR, libraries, assets, and runtime exist """
    if not version_id or not minecraft_directory:
        return False

    abs_dir = os.path.abspath(minecraft_directory)
    version_json_path = os.path.join(abs_dir, "versions", version_id, f"{version_id}.json")
    if not os.path.isfile(version_json_path):
        return False

    try:
        with open(version_json_path, "r", encoding="utf-8") as file:
            raw_data = json.load(file)
        if not isinstance(raw_data, dict) or not raw_data.get("id"):
            return False
        if "mainClass" not in raw_data and "inheritsFrom" not in raw_data:
            return False

        if "inheritsFrom" in raw_data:
            parent_id = raw_data["inheritsFrom"]
            parent_jar = os.path.join(abs_dir, "versions", parent_id, f"{parent_id}.jar")
            if not os.path.isfile(parent_jar) or os.path.getsize(parent_jar) == 0:
                return False
            data = inherit_json(raw_data, abs_dir)
        else:
            data = raw_data

        candidate_jars = [os.path.join(abs_dir, "versions", version_id, f"{version_id}.jar")]
        if "inheritsFrom" in raw_data:
            parent_id = raw_data["inheritsFrom"]
            candidate_jars.append(os.path.join(abs_dir, "versions", parent_id, f"{parent_id}.jar"))
        if "jar" in data:
            jar_id = data["jar"]
            candidate_jars.append(os.path.join(abs_dir, "versions", jar_id, f"{jar_id}.jar"))

        if "inheritsFrom" not in raw_data:
            if not os.path.isfile(candidate_jars[0]) or os.path.getsize(candidate_jars[0]) == 0:
                return False
        elif not any(os.path.isfile(jar) and os.path.getsize(jar) > 0 for jar in candidate_jars):
            return False

        classpath_entries = [
            entry
            for entry in minecraft_launcher_lib.command.get_libraries(data, abs_dir).split(os.pathsep)
            if entry
        ]
        for library_path in classpath_entries[:-1]:
            if not os.path.isfile(library_path) or os.path.getsize(library_path) == 0:
                return False

        asset_index_id = data.get("assetIndex", {}).get("id") if isinstance(data.get("assetIndex"), dict) else None
        if asset_index_id:
            asset_index_path = os.path.join(abs_dir, "assets", "indexes", f"{asset_index_id}.json")
            if not os.path.isfile(asset_index_path) or os.path.getsize(asset_index_path) == 0:
                return False

        jvm_component = data.get("javaVersion", {}).get("component") if isinstance(data.get("javaVersion"), dict) else None
        if jvm_component:
            bundled_java = minecraft_launcher_lib.runtime.get_executable_path(jvm_component, abs_dir)
            if not bundled_java or not os.path.isfile(bundled_java):
                return False

        return True
    except Exception:
        return False


def get_valid_installed_versions(minecraft_directory):
    """ Return locally installed version IDs whose files are complete and uncorrupted """
    versions_dir = os.path.join(minecraft_directory, "versions")
    if not os.path.isdir(versions_dir):
        return []

    valid_entries = []
    try:
        candidates = os.listdir(versions_dir)
    except OSError:
        return []

    for version_id in candidates:
        if not is_version_installed_properly(minecraft_directory, version_id):
            continue
        json_path = os.path.join(versions_dir, version_id, f"{version_id}.json")
        try:
            with open(json_path, "r", encoding="utf-8") as file:
                release_time = str(json.load(file).get("releaseTime", ""))
        except Exception:
            release_time = ""
        valid_entries.append((release_time, version_id))

    valid_entries.sort(key=lambda item: item[0], reverse=True)
    return [version_id for _, version_id in valid_entries]


def get_available_versions():
    """ Retrieve all official release versions from Mojang servers """
    version_list = []
    try:
        for version in minecraft_launcher_lib.utils.get_version_list():
            if version.get("type") == "release":
                version_list.append(version["id"])
    except Exception:
        pass
    return version_list


def get_installed_and_available_versions(selected_profile):
    """ Retrieve valid locally installed versions first, merged with official Mojang releases if online """
    if selected_profile is None:
        return get_available_versions()

    installed_versions = get_valid_installed_versions(selected_profile.profile_directory)
    seen = set(installed_versions)
    merged_versions = list(installed_versions)

    for remote_version in get_available_versions():
        if remote_version not in seen:
            merged_versions.append(remote_version)
            seen.add(remote_version)

    return merged_versions


def install_modloader(target_profile, loader_name, target_version=None):
    """ Validate compatibility, install the requested modloader, and assign it to the profile """
    if target_profile is None:
        raise ValueError("No profile selected.")

    mc_version = (target_version or target_profile.version or "").strip()
    if not mc_version:
        raise ValueError("No Minecraft version selected.")

    profile_dir = os.path.abspath(target_profile.profile_directory)
    os.makedirs(profile_dir, exist_ok=True)

    if is_modded_version(mc_version, profile_dir):
        raise ValueError(
            f"Version '{mc_version}' already uses a modloader. Please select a vanilla Minecraft version first."
        )

    mod_loader = minecraft_launcher_lib.mod_loader.get_mod_loader(loader_name.lower())
    display_name = mod_loader.get_name()

    try:
        if not mod_loader.is_minecraft_version_supported(mc_version):
            raise ValueError(f"{display_name} is not compatible with Minecraft {mc_version}.")
        loader_version = mod_loader.get_latest_loader_version(mc_version)
    except requests.RequestException as error:
        raise ConnectionError(
            f"Internet connection required to verify and install {display_name}."
        ) from error
    except (
        minecraft_launcher_lib.exceptions.UnsupportedVersion,
        minecraft_launcher_lib.exceptions.VersionNotFound,
    ) as error:
        raise ValueError(f"{display_name} is not compatible with Minecraft {mc_version}.") from error

    installed_version_id = mod_loader.get_installed_version(mc_version, loader_version)
    target_version_dir = os.path.join(profile_dir, "versions", installed_version_id)

    if is_version_installed_properly(profile_dir, installed_version_id):
        profile.edit_profile_data(target_profile.name, target_profile.name, installed_version_id)
        return f"{display_name} is already installed ({installed_version_id}). Profile updated."

    if os.path.exists(target_version_dir):
        shutil.rmtree(target_version_dir, ignore_errors=True)

    try:
        if not is_version_installed_properly(profile_dir, mc_version):
            minecraft_launcher_lib.install.install_minecraft_version(mc_version, profile_dir)

        profile.create_dummy_launcher_config(profile_dir, mc_version)
        java_executable = resolve_java_executable(profile_dir, mc_version)
        mod_loader.install(
            mc_version,
            profile_dir,
            loader_version=loader_version,
            java=java_executable,
        )

        if not is_version_installed_properly(profile_dir, installed_version_id):
            raise RuntimeError(f"{display_name} installation finished with missing files.")
    except requests.RequestException as error:
        shutil.rmtree(target_version_dir, ignore_errors=True)
        raise ConnectionError(
            f"Network error while downloading {display_name} for Minecraft {mc_version}."
        ) from error
    except subprocess.CalledProcessError as error:
        shutil.rmtree(target_version_dir, ignore_errors=True)
        stderr_output = ""
        if error.stderr:
            stderr_output = error.stderr.decode("utf-8", errors="replace") if isinstance(error.stderr, bytes) else str(error.stderr)
            stderr_output = stderr_output.strip().splitlines()[-1] if stderr_output.strip() else ""
        detail = f": {stderr_output}" if stderr_output else "."
        raise RuntimeError(f"{display_name} installer failed{detail}") from error
    except Exception:
        shutil.rmtree(target_version_dir, ignore_errors=True)
        raise

    profile.edit_profile_data(target_profile.name, target_profile.name, installed_version_id)
    return f"{display_name} installed successfully ({installed_version_id})!"


def spawn_minecraft_process(version_id, minecraft_directory, options):
    """ Build the launch command, validate Java, and spawn an isolated Minecraft subprocess """
    abs_dir = os.path.abspath(minecraft_directory)
    os.makedirs(abs_dir, exist_ok=True)

    launch_options = dict(options or {})
    launch_options.setdefault("gameDirectory", abs_dir)

    command = minecraft_launcher_lib.command.get_minecraft_command(version_id, abs_dir, launch_options)
    java_binary = command[0]
    if os.path.sep in java_binary or "/" in java_binary:
        if not os.path.isfile(java_binary):
            raise FileNotFoundError(
                f"Java executable not found at '{java_binary}'. Check your Settings."
            )
    elif shutil.which(java_binary) is None:
        raise FileNotFoundError(
            "Java executable was not found on your system. Check your Settings or reinstall the game version."
        )

    return subprocess.Popen(
        command,
        cwd=abs_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP,
    )


def install_and_launch_game(target_profile, account=None):
    """ Verify or download Minecraft game files and spawn the game process for a profile """
    if target_profile is None:
        raise ValueError("No profile selected.")

    profile_dir = os.path.abspath(target_profile.profile_directory)
    os.makedirs(profile_dir, exist_ok=True)
    version_id = target_profile.version

    if not is_version_installed_properly(profile_dir, version_id):
        version_json_path = os.path.join(profile_dir, "versions", version_id, f"{version_id}.json")
        if is_modded_version(version_id, profile_dir) and not os.path.isfile(version_json_path):
            raise RuntimeError(
                f"Modded version '{version_id}' is missing or corrupted. Please reinstall the modloader from Edit Profile."
            )

        had_json_before = os.path.isfile(version_json_path)
        try:
            minecraft_launcher_lib.install.install_minecraft_version(version_id, profile_dir)
        except requests.RequestException as error:
            if not had_json_before:
                shutil.rmtree(os.path.join(profile_dir, "versions", version_id), ignore_errors=True)
            raise ConnectionError(
                f"Cannot download or repair Minecraft '{version_id}': no internet connection."
            ) from error
        except minecraft_launcher_lib.exceptions.VersionNotFound as error:
            raise ValueError(f"Minecraft version '{version_id}' could not be found.") from error

        if not is_version_installed_properly(profile_dir, version_id):
            raise RuntimeError(
                f"Version '{version_id}' installation is incomplete or corrupted. Please reinstall it."
            )

    options = target_profile.options or get_options(account, game_directory=profile_dir)
    return spawn_minecraft_process(version_id, profile_dir, options)


def wait_minecraft_process(process):
    """ Drain game output to prevent pipe deadlocks and raise an error if Minecraft crashes """
    recent_lines = deque(maxlen=30)
    if process.stdout is not None:
        try:
            for line in process.stdout:
                stripped = line.strip()
                if stripped:
                    recent_lines.append(stripped)
        except Exception:
            pass
        finally:
            try:
                process.stdout.close()
            except Exception:
                pass

    return_code = process.wait()
    time.sleep(0.5)

    if return_code != 0:
        error_keywords = ("exception", "error", "fatal", "could not", "unsupported", "incompatible", "failed")
        summary = next(
            (line for line in reversed(recent_lines) if any(k in line.lower() for k in error_keywords)),
            recent_lines[-1] if recent_lines else "",
        )
        if len(summary) > 180:
            summary = summary[:177] + "..."
        if summary:
            raise RuntimeError(f"Minecraft crashed (code {return_code}): {summary}")
        raise RuntimeError(f"Minecraft exited unexpectedly (code {return_code}). Check the profile logs folder.")
