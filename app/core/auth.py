import json
import os
import time
import requests
import minecraft_launcher_lib.microsoft_account as mla

"""
=== AUTHENTICATION CONFIGURATION ===
"""
CLIENT_ID = "c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb"
DEVICE_CODE_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode"
TOKEN_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/token"
SCOPE = "XboxLive.signin offline_access"
ACCOUNT_FILE = "data/account.json"
FORM_HEADERS = {"Content-Type": "application/x-www-form-urlencoded"}
EXPIRED_TOKEN_ERRORS = {"invalid_grant", "interaction_required", "invalid_client", "unauthorized_client"}


class SessionExpiredError(Exception):
    """ Raised when the saved Microsoft refresh token is expired or revoked """


"""
=== MICROSOFT OAUTH FLOW ===
"""
def request_device_code():
    """ Initiate Microsoft OAuth2 device code flow and retrieve verification code """
    payload = {
        "client_id": CLIENT_ID,
        "scope": SCOPE,
    }
    try:
        response = requests.post(DEVICE_CODE_URL, data=payload, headers=FORM_HEADERS, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        raise ConnectionError("Unable to reach Microsoft authentication servers. Check your internet connection.") from error


def poll_device_token(device_code, interval=5, expires_in=900, stop_event=None):
    """ Poll Microsoft OAuth2 token endpoint until the user approves or the code expires """
    start_time = time.time()
    payload = {
        "client_id": CLIENT_ID,
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        "device_code": device_code,
    }

    current_interval = interval
    while time.time() - start_time < expires_in:
        if stop_event and stop_event.is_set():
            return None

        time.sleep(current_interval)

        if stop_event and stop_event.is_set():
            return None

        try:
            response = requests.post(TOKEN_URL, data=payload, headers=FORM_HEADERS, timeout=15)
            response_data = response.json()
        except (requests.RequestException, ValueError):
            continue

        if response.status_code == 200 and "access_token" in response_data:
            return response_data

        error_type = response_data.get("error")
        if error_type == "authorization_pending":
            continue
        if error_type == "slow_down":
            current_interval += 5
            continue
        if error_type == "expired_token":
            raise TimeoutError("The verification code has expired. Please try again.")
        if error_type == "access_denied":
            raise PermissionError("Login was canceled on the Microsoft page.")

        error_description = response_data.get("error_description", error_type or f"HTTP {response.status_code}")
        raise RuntimeError(f"Microsoft authentication error: {error_description}")

    raise TimeoutError("Authentication timed out. Please try again.")


"""
=== XBOX AND MINECRAFT SERVICES ===
"""
def complete_login_with_token(ms_access_token, ms_refresh_token, status_callback=None):
    """ Exchange Microsoft token for Xbox Live, XSTS, and Minecraft profile credentials """
    try:
        if status_callback:
            status_callback("Authenticating with Xbox Live...")

        xbl_response = mla.authenticate_with_xbl(ms_access_token)
        xbl_token = xbl_response.get("Token")
        user_claims = xbl_response.get("DisplayClaims", {}).get("xui", [])
        if not xbl_token or not user_claims or "uhs" not in user_claims[0]:
            raise RuntimeError("Xbox Live authentication failed.")
        user_hash = user_claims[0]["uhs"]

        if status_callback:
            status_callback("Requesting XSTS authorization...")

        xsts_response = mla.authenticate_with_xsts(xbl_token)
        if "Token" not in xsts_response:
            xsts_error = xsts_response.get("XErr")
            if xsts_error == 2148916233:
                raise RuntimeError(
                    "This Microsoft account does not have an Xbox Live profile. "
                    "Visit https://www.xbox.com to set up a Gamertag."
                )
            if xsts_error == 2148916238:
                raise RuntimeError("This account is a child account and must be added to a Microsoft Family.")
            raise RuntimeError(f"Xbox XSTS authorization failed (code: {xsts_error}).")
        xsts_token = xsts_response["Token"]

        if status_callback:
            status_callback("Connecting to Minecraft Services...")

        mc_auth = mla.authenticate_with_minecraft(user_hash, xsts_token)
        mc_access_token = mc_auth.get("access_token")
        if not mc_access_token:
            raise RuntimeError("Failed to authenticate with Minecraft Services.")

        if status_callback:
            status_callback("Fetching Minecraft profile...")

        mc_profile = mla.get_profile(mc_access_token)
        if mc_profile.get("error") == "NOT_FOUND":
            raise RuntimeError("This Microsoft account does not own Minecraft Java Edition.")
        if "name" not in mc_profile or "id" not in mc_profile:
            raise RuntimeError("Failed to retrieve Minecraft profile details.")
    except requests.RequestException as error:
        raise ConnectionError("Network error while contacting Xbox Live or Minecraft Services.") from error

    return {
        "name": mc_profile["name"],
        "id": mc_profile["id"],
        "access_token": mc_access_token,
        "refresh_token": ms_refresh_token,
        "skins": mc_profile.get("skins", []),
        "capes": mc_profile.get("capes", []),
        "saved_at": time.time(),
    }


def refresh_account_token(refresh_token, status_callback=None):
    """ Refresh Minecraft account credentials using the saved Microsoft refresh token """
    payload = {
        "client_id": CLIENT_ID,
        "scope": SCOPE,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }

    try:
        response = requests.post(TOKEN_URL, data=payload, headers=FORM_HEADERS, timeout=15)
    except requests.RequestException as error:
        raise ConnectionError("Unable to refresh Microsoft session while offline.") from error

    try:
        response_data = response.json()
    except ValueError:
        response_data = {}

    if response.status_code == 200 and "access_token" in response_data:
        new_ms_access_token = response_data["access_token"]
        new_ms_refresh_token = response_data.get("refresh_token", refresh_token)
        account_data = complete_login_with_token(new_ms_access_token, new_ms_refresh_token, status_callback)
        save_account(account_data)
        return account_data

    error_code = response_data.get("error", "")
    if response.status_code in (400, 401) and error_code in EXPIRED_TOKEN_ERRORS:
        raise SessionExpiredError("Session expired or revoked refresh token.")

    raise ConnectionError(f"Temporary error while refreshing Microsoft token (HTTP {response.status_code}).")


"""
=== ACCOUNT SESSION MANAGEMENT ===
"""
def save_account(account_data):
    """ Save account data to local JSON file """
    os.makedirs(os.path.dirname(ACCOUNT_FILE), exist_ok=True)
    with open(ACCOUNT_FILE, "w", encoding="utf-8") as file:
        json.dump(account_data, file, indent=4)


def load_account():
    """ Load saved account data from local JSON file """
    if not os.path.exists(ACCOUNT_FILE):
        return None
    try:
        with open(ACCOUNT_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        required_keys = ("name", "id", "access_token", "refresh_token")
        if isinstance(data, dict) and all(data.get(key) for key in required_keys):
            return data
    except (OSError, ValueError, TypeError):
        return None
    return None


def remove_account():
    """ Delete saved account data from local JSON file """
    if os.path.exists(ACCOUNT_FILE):
        try:
            os.remove(ACCOUNT_FILE)
        except OSError:
            pass
