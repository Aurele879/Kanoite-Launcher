import json
import os
import pickle
import shutil
from core import config

"""
=== PROFILE MODEL ===
"""
PROFILES_FILE = "data/profiles.dat"
ALLOWED_CHARACTERS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")
RESERVED_NAMES = {
    "none", "con", "prn", "aux", "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}


class Profile:
    """ Represent an isolated Minecraft profile with its own game directory and version """

    def __init__(self, name, version):
        """ Initialize a profile with default launch settings """
        self.name = name
        self.version = version
        self.options = None
        self.profile_directory = "game/" + self.name

    def set_options(self, options):
        """ Update launch options for the profile """
        self.options = options


"""
=== PROFILE STORAGE AND VALIDATION ===
"""
def get_profiles_list():
    """ Load stored profiles list from disk safely """
    if not os.path.exists(PROFILES_FILE) or os.path.getsize(PROFILES_FILE) == 0:
        return []
    try:
        with open(PROFILES_FILE, "rb") as file:
            loaded = pickle.load(file)
        if isinstance(loaded, list):
            return [p for p in loaded if hasattr(p, "name") and hasattr(p, "version")]
    except Exception:
        pass
    return []


def save_profiles(profile_list):
    """ Save the given list of profiles to disk """
    os.makedirs(os.path.dirname(PROFILES_FILE), exist_ok=True)
    with open(PROFILES_FILE, "wb") as file:
        pickle.dump(profile_list, file)


def get_profile_list_by_name():
    """ Return a list containing all profile names """
    return [p.name for p in get_profiles_list()]


def get_profile_from_name(name):
    """ Find and return a profile matching the given name """
    for current_profile in get_profiles_list():
        if current_profile.name == name:
            return current_profile
    return None


def verify_str(name_to_verify):
    """ Verify that a profile name is non-reserved and contains only allowed characters """
    if not name_to_verify:
        return False
    lowered = name_to_verify.lower()
    if lowered in RESERVED_NAMES or lowered.startswith("nigg"):
        return False
    return all(char in ALLOWED_CHARACTERS for char in name_to_verify)


def _validate_profile_inputs(profile_name, selected_version, existing_names, current_name=None):
    """ Validate profile name and version, returning (is_valid, error_message) """
    if not profile_name:
        return False, "Please enter a profile name."
    lowered = profile_name.lower()
    if lowered in RESERVED_NAMES or lowered.startswith("nigg"):
        return False, "This profile name is reserved or not allowed."
    if not all(char in ALLOWED_CHARACTERS for char in profile_name):
        return False, "Profile name can only contain letters, numbers, '_' and '-'."

    existing_lower = {name.lower() for name in existing_names}
    if (current_name is None or lowered != current_name.lower()) and lowered in existing_lower:
        return False, f"A profile named '{profile_name}' already exists."

    if not selected_version:
        return False, "Please select a Minecraft version."

    return True, None


def create_dummy_launcher_config(profile_directory, version):
    """ Create a standard launcher_profiles.json file required by modloader installers """
    configuration_data = {
        "profiles": {
            "Default": {
                "name": "Default",
                "type": "custom",
                "created": "2026-01-01T00:00:00.000Z",
                "lastUsed": "2026-01-01T00:00:00.000Z",
                "icon": "Grass",
                "lastVersionId": version,
            }
        },
        "settings": {
            "crashAssistance": True,
            "enableAdvanced": True,
        },
        "launcherVersion": {
            "format": 21,
            "name": "2.x",
            "profilesFormat": 3,
        },
    }
    os.makedirs(profile_directory, exist_ok=True)
    config_file_path = os.path.join(profile_directory, "launcher_profiles.json")
    with open(config_file_path, "w", encoding="utf-8") as file:
        json.dump(configuration_data, file, indent=4)


"""
=== PROFILE OPERATIONS ===
"""
def create_profile_data(profile_name, selected_version):
    """ Validate input and create a new isolated Minecraft profile """
    profile_list = get_profiles_list()
    is_valid, error_message = _validate_profile_inputs(
        profile_name,
        selected_version,
        [p.name for p in profile_list],
    )
    if not is_valid:
        return False, error_message

    try:
        instance_directory = f"game/{profile_name}"
        os.makedirs(instance_directory, exist_ok=True)
        create_dummy_launcher_config(instance_directory, selected_version)
        profile_list.append(Profile(profile_name, selected_version))
        save_profiles(profile_list)
        config.set_last_used_profile(profile_name)
        return True, f"Profile '{profile_name}' created."
    except Exception as error:
        return False, f"Unable to create profile: {error}"


def edit_profile_data(old_name, new_name, new_version):
    """ Modify an existing profile name and game version """
    profile_list = get_profiles_list()
    target_index = next((i for i, p in enumerate(profile_list) if p.name == old_name), -1)
    if target_index == -1:
        return False, "Profile not found."

    is_valid, error_message = _validate_profile_inputs(
        new_name,
        new_version,
        [p.name for p in profile_list],
        current_name=old_name,
    )
    if not is_valid:
        return False, error_message

    try:
        old_profile = profile_list[target_index]
        old_directory = os.path.abspath(old_profile.profile_directory)
        new_directory = os.path.abspath(f"game/{new_name}")
        os.makedirs(old_directory, exist_ok=True)

        if old_name != new_name and os.path.exists(old_directory):
            if os.path.normcase(old_directory) != os.path.normcase(new_directory) and os.path.exists(new_directory):
                return False, f"Directory 'game/{new_name}' already exists on disk."
            os.rename(old_directory, new_directory)

        create_dummy_launcher_config(new_directory, new_version)
        profile_list[target_index] = Profile(new_name, new_version)

        save_profiles(profile_list)
        config.set_last_used_profile(new_name)
        return True, f"Profile '{new_name}' updated."
    except Exception as error:
        return False, f"Unable to edit profile: {error}"


def delete_profile_data(profile_name):
    """ Remove an existing profile and delete its instance directory """
    profile_list = get_profiles_list()
    target_index = next((i for i, p in enumerate(profile_list) if p.name == profile_name), -1)
    if target_index == -1:
        return False, "Profile not found."

    try:
        profile_to_delete = profile_list[target_index]
        if os.path.exists(profile_to_delete.profile_directory):
            shutil.rmtree(profile_to_delete.profile_directory)
        profile_list.pop(target_index)
        save_profiles(profile_list)

        remaining_profiles = [p.name for p in profile_list]
        config.set_last_used_profile(remaining_profiles[0] if remaining_profiles else "none")
        return True, f"Profile '{profile_name}' has been deleted."
    except Exception as error:
        return False, f"Unable to delete profile: {error}"


def open_directory(profile_name=None, custom_directory=None):
    """ Open the target profile folder, custom directory, or root game directory in Explorer """
    try:
        if custom_directory:
            os.makedirs(custom_directory, exist_ok=True)
            absolute_path = os.path.abspath(custom_directory)
        else:
            target_profile = get_profile_from_name(profile_name) if profile_name else None
            if target_profile and os.path.exists(target_profile.profile_directory):
                absolute_path = os.path.abspath(target_profile.profile_directory)
            else:
                os.makedirs("game", exist_ok=True)
                absolute_path = os.path.abspath("game")
        os.startfile(absolute_path)
        return True, None
    except Exception as error:
        return False, f"Unable to open directory: {error}"
