import json
import os
import pickle
import shutil
from core import config

"""
=== PROFILE MODEL ===
"""
PROFILES_FILE = "data/profiles.dat"


class Profile:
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
    """ Load stored profiles list from disk """
    if not os.path.exists(PROFILES_FILE) or os.path.getsize(PROFILES_FILE) == 0:
        return []
    with open(PROFILES_FILE, "rb") as file:
        return pickle.load(file)


def save_profiles(profile_list):
    """ Save the given list of profiles to disk """
    with open(PROFILES_FILE, "wb") as file:
        pickle.dump(profile_list, file)


def get_profile_list_by_name():
    """ Return a list containing all profile names """
    return [profile.name for profile in get_profiles_list()]


def get_profile_from_name(name):
    """ Find and return a profile matching the given name """
    for profile in get_profiles_list():
        if profile.name == name:
            return profile
    return None


def verify_str(name_to_verify):
    """ Verify that a profile name contains only allowed characters """
    allowed_characters = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
    if name_to_verify == "" or name_to_verify == "none" or name_to_verify.startswith("nigg"):
        return False
    for char in name_to_verify:
        if char not in allowed_characters:
            return False
    return True


def create_dummy_launcher_config(profile_directory, version):
    """ Create a standard launcher_profiles JSON file in the profile directory """
    configuration_data = {
        "profiles": {
            "Default": {
                "name": "Default",
                "type": "custom",
                "created": "2026-01-01T00:00:00.000Z",
                "lastUsed": "2026-01-01T00:00:00.000Z",
                "icon": "Grass",
                "lastVersionId": version
            }
        },
        "settings": {
            "crashAssistance": True,
            "enableAdvanced": True
        },
        "launcherVersion": {
            "format": 21,
            "name": "2.x",
            "profilesFormat": 3
        }
    }
    config_file_path = os.path.join(profile_directory, "launcher_profiles.json")
    if os.path.exists(config_file_path):
        os.remove(config_file_path)
    os.makedirs(profile_directory, exist_ok=True)
    with open(config_file_path, "w", encoding="utf-8") as file:
        json.dump(configuration_data, file, indent=4)


"""
=== PROFILE OPERATIONS ===
"""
def create_profile_data(profile_name, selected_version):
    """ Validate input and create a new isolated Minecraft profile """
    profile_list = get_profiles_list()
    if not verify_str(profile_name) or profile_name in [p.name for p in profile_list]:
        return False, "Invalid Name."
    if not selected_version:
        return False, "Please select a Minecraft version."

    try:
        instance_directory = f"game/{profile_name}"
        os.mkdir(instance_directory)
        create_dummy_launcher_config(instance_directory, selected_version)
        profile_list.append(Profile(profile_name, selected_version))
        save_profiles(profile_list)
        config.set_last_used_profile(profile_name)
        return True, f"Profile '{profile_name}' created."
    except Exception as error:
        return False, f"Unable to create profile: {str(error)}"


def edit_profile_data(old_name, new_name, new_version):
    """ Modify an existing profile name and game version """
    profile_list = get_profiles_list()
    existing_names = [p.name for p in profile_list]
    if (new_name != old_name and new_name in existing_names) or not verify_str(new_name):
        return False, "Invalid Name."
    if not new_version:
        return False, "Please select a Minecraft version."

    target_index = next((i for i, p in enumerate(profile_list) if p.name == old_name), -1)
    if target_index == -1:
        return False, "Profile not found."

    try:
        old_profile = profile_list[target_index]
        old_directory = old_profile.profile_directory
        new_directory = os.path.join("game", new_name)
        create_dummy_launcher_config(old_directory, new_version)
        if old_directory != new_directory:
            os.rename(old_directory, new_directory)
        profile_list[target_index] = Profile(new_name, new_version)

        save_profiles(profile_list)
        config.set_last_used_profile(new_name)
        return True, f"Profile '{new_name}' updated."
    except Exception as error:
        return False, f"Unable to edit profile: {str(error)}"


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
        return False, f"Unable to delete profile: {str(error)}"


def open_directory(profile_name=None):
    """ Open the target profile folder or the root game directory in the system file explorer """
    try:
        profile = get_profile_from_name(profile_name) if profile_name else None
        if profile and os.path.exists(profile.profile_directory):
            absolute_path = os.path.abspath(profile.profile_directory)
        else:
            absolute_path = os.path.abspath("game")
        os.startfile(absolute_path)
        return True, None
    except Exception as error:
        return False, f"Unable to open directory: {str(error)}"
