import threading
import webbrowser
from nicegui import app, run, ui
from core import auth, config, discord, game, integrated, profile
from ui.gui import GUI

"""
=== CONTROLLER HELPERS ===
"""
def find_element(element_type, identifier):
    """ Locate a NiceGUI widget in the active client tree by type and text or label """
    for element in ui.context.client.elements.values():
        if isinstance(element, element_type):
            if getattr(element, "text", None) == identifier or getattr(element, "label", None) == identifier:
                return element
    return None


def hide_window():
    """ Hide the native launcher window while Minecraft is running """
    try:
        if app.native.main_window:
            app.native.main_window.hide()
    except Exception:
        pass


def show_window():
    """ Restore the native launcher window after Minecraft exits """
    try:
        if app.native.main_window:
            app.native.main_window.show()
    except Exception:
        pass


"""
=== WIRED NICEGUI CONTROLLER ===
"""
class LauncherGUI(GUI):
    def __init__(self):
        """ Register all base GUI routes, initialize runtime state, and add the root route """
        super().__init__()
        self.current_account = None
        self.pending_launch_profile = None
        self.pending_launch_integrated = False
        self.loading_status_text = "Downloading game files ..."
        self.stop_auth_event = threading.Event()
        self.auth_in_progress = False
        self.current_verification_uri = "https://www.microsoft.com/link"
        ui.page("/")(self.index_page)

    def _start_silent_refresh(self, refresh_token):
        """ Refresh Microsoft credentials silently in a background thread """
        def silent_refresh():
            try:
                self.current_account = auth.refresh_account_token(refresh_token)
            except Exception:
                pass

        threading.Thread(target=silent_refresh, daemon=True).start()

    def index_page(self):
        """ Handle automatic sign-in on startup and redirect to the appropriate page """
        account = auth.load_account()
        if account:
            self.current_account = account
            self._start_silent_refresh(account.get("refresh_token", ""))
            ui.navigate.to("/main")
        else:
            ui.navigate.to("/login")

    def main_page(self):
        """ Wire all interactive widgets on the main page """
        super().main_page()

        play_button = find_element(ui.button, "Play")
        settings_button = find_element(ui.button, "Settings")
        integrated_checkbox = find_element(ui.checkbox, "Integrated Profile")
        add_profile_button = find_element(ui.button, "+")
        profiles_dropdown = find_element(ui.dropdown_button, "Select a Profile")
        edit_profile_button = find_element(ui.button, "Edit Profile")
        logout_button = find_element(ui.button, "Logout")

        profile_names = profile.get_profile_list_by_name()
        selected_name = config.get_last_used_profile()
        if selected_name not in profile_names:
            selected_name = profile_names[0] if profile_names else "none"
            config.set_last_used_profile(selected_name)

        def format_profile_label(name):
            return name[:10] + "..." if len(name) > 10 else name

        if profiles_dropdown is not None:
            if selected_name != "none":
                profiles_dropdown.set_text(format_profile_label(selected_name))

            def select_profile(name):
                config.set_last_used_profile(name)
                profiles_dropdown.set_text(format_profile_label(name))

            with profiles_dropdown:
                if profile_names:
                    for name in profile_names:
                        ui.item(name, on_click=lambda n=name: select_profile(n))
                else:
                    ui.item("No profiles available").props("disable")

        def update_profile_controls_state(is_integrated):
            for widget in (add_profile_button, profiles_dropdown, edit_profile_button):
                if widget is not None:
                    if is_integrated:
                        widget.disable()
                    else:
                        widget.enable()

        def on_integrated_change(event):
            is_integrated = bool(event.value)
            config.set_integrated_profile(is_integrated)
            update_profile_controls_state(is_integrated)

        if integrated_checkbox is not None:
            initial_integrated = config.get_integrated_profile()
            integrated_checkbox.set_value(initial_integrated)
            integrated_checkbox.on_value_change(on_integrated_change)
            update_profile_controls_state(initial_integrated)

        def handle_play():
            if not self.current_account:
                self.current_account = auth.load_account()
                if not self.current_account:
                    ui.notify("Please connect to your Microsoft account first.", type="negative")
                    ui.navigate.to("/login")
                    return

            if config.get_integrated_profile():
                self.pending_launch_profile = None
                self.pending_launch_integrated = True
                self.loading_status_text = f"Downloading and launching Integrated Profile ({integrated.MC_VERSION} Fabric)..."
                ui.navigate.to("/loading")
                return

            active_name = config.get_last_used_profile()
            if active_name == "none" or not active_name:
                ui.notify("Create a profile first !", type="negative")
                return

            selected_profile = profile.get_profile_from_name(active_name)
            if selected_profile is None:
                ui.notify("Selected profile could not be found.", type="negative")
                return

            config.set_last_used_profile(active_name)
            selected_profile.set_options(game.get_options(self.current_account))
            self.pending_launch_integrated = False
            self.pending_launch_profile = selected_profile
            self.loading_status_text = f"Downloading and launching {selected_profile.name} ({selected_profile.version})..."
            ui.navigate.to("/loading")

        def handle_edit_profile():
            active_name = config.get_last_used_profile()
            if active_name == "none" or profile.get_profile_from_name(active_name) is None:
                ui.notify("Select a profile first !", type="negative")
                return
            ui.navigate.to("/edit-profile")

        def handle_logout():
            auth.remove_account()
            self.current_account = None
            ui.notify("Logged out.", type="info")
            ui.navigate.to("/login")

        if play_button is not None:
            play_button.on_click(handle_play)
        if settings_button is not None:
            settings_button.on_click(lambda: ui.navigate.to("/settings"))
        if add_profile_button is not None:
            add_profile_button.on_click(lambda: ui.navigate.to("/create-profile"))
        if edit_profile_button is not None:
            edit_profile_button.on_click(handle_edit_profile)
        if logout_button is not None:
            logout_button.on_click(handle_logout)

    def settings_page(self):
        """ Wire all interactive widgets on the settings page """
        super().settings_page()

        demo_checkbox = find_element(ui.checkbox, "Demo Mode")
        java_path_input = find_element(ui.input, "Custom Java Path : ")
        open_files_button = find_element(ui.button, "Open Game Files")
        back_button = find_element(ui.button, "<- Back")

        def handle_open_files():
            success, error_message = profile.open_directory(config.get_last_used_profile())
            if not success and error_message:
                ui.notify(error_message, type="negative")

        if demo_checkbox is not None:
            demo_checkbox.set_value(config.get_demo_mode())
            demo_checkbox.on_value_change(lambda e: config.set_demo_mode(e.value))
        if java_path_input is not None:
            java_path_input.set_value(config.get_custom_java_path())
            java_path_input.on_value_change(lambda e: config.set_custom_java_path(e.value))
        if open_files_button is not None:
            open_files_button.on_click(handle_open_files)
        if back_button is not None:
            back_button.on_click(lambda: ui.navigate.to("/main"))

    def login_page(self):
        """ Wire all interactive widgets on the Microsoft login page """
        super().login_page()

        status_label = find_element(ui.label, "Please enter your code to login.")
        code_display = find_element(ui.label, "----")
        get_code_button = find_element(ui.button, "Get Code")
        login_button = find_element(ui.button, "Login")

        def set_status(message):
            if status_label is not None and not status_label.is_deleted:
                status_label.set_text(message)

        async def start_microsoft_login():
            self.stop_auth_event.set()
            self.stop_auth_event = threading.Event()
            self.auth_in_progress = True

            if get_code_button is not None:
                get_code_button.disable()
            set_status("Connecting to Microsoft services...")

            try:
                device_data = await run.io_bound(auth.request_device_code)
                if self.stop_auth_event.is_set():
                    return

                user_code = device_data["user_code"]
                device_code = device_data["device_code"]
                self.current_verification_uri = device_data.get("verification_uri", "https://www.microsoft.com/link")
                interval = device_data.get("interval", 5)
                expires_in = device_data.get("expires_in", 900)

                if code_display is not None:
                    code_display.set_text(user_code)
                set_status(f"Enter this code on {self.current_verification_uri}")
                ui.notify(f"Verification code: {user_code}", type="info")
                webbrowser.open(self.current_verification_uri)

                token_data = await run.io_bound(
                    auth.poll_device_token,
                    device_code,
                    interval,
                    expires_in,
                    self.stop_auth_event,
                    set_status
                )

                if self.stop_auth_event.is_set() or token_data is None:
                    return

                account = await run.io_bound(
                    auth.complete_login_with_token,
                    token_data["access_token"],
                    token_data.get("refresh_token", ""),
                    set_status
                )

                auth.save_account(account)
                self.current_account = account
                self.auth_in_progress = False
                ui.notify(f"Welcome, {account['name']}!", type="positive")
                ui.navigate.to("/main")
            except Exception as error:
                self.auth_in_progress = False
                if get_code_button is not None and not get_code_button.is_deleted:
                    get_code_button.enable()
                set_status("Authentication failed. Please try again.")
                ui.notify(str(error), type="negative")

        async def handle_login_click():
            if self.auth_in_progress:
                webbrowser.open(self.current_verification_uri)
                ui.notify("Complete the sign-in in your browser.", type="info")
            else:
                await start_microsoft_login()

        if get_code_button is not None:
            get_code_button.on_click(start_microsoft_login)
        if login_button is not None:
            login_button.on_click(handle_login_click)

    def create_profile_page(self):
        """ Wire all interactive widgets on the profile creation page """
        super().create_profile_page()

        name_input = find_element(ui.input, "Profile Name")
        version_select = find_element(ui.select, "Version")
        create_button = find_element(ui.button, "Create")
        back_button = find_element(ui.button, "<- Back")

        async def load_versions():
            versions = await run.io_bound(game.get_available_versions)
            if version_select is not None and not version_select.is_deleted:
                version_select.set_options(versions)
                if versions:
                    version_select.set_value(versions[0])
                else:
                    ui.notify("Unable to fetch Minecraft versions. Please check your internet connection.", type="warning")

        def handle_create():
            profile_name = str(name_input.value or "").strip() if name_input is not None else ""
            selected_version = version_select.value if version_select is not None else ""
            success, message = profile.create_profile_data(profile_name, selected_version)
            if success:
                ui.notify(message, type="positive")
                ui.navigate.to("/main")
            else:
                ui.notify(message, type="negative")

        ui.timer(0.05, load_versions, once=True)

        if create_button is not None:
            create_button.on_click(handle_create)
        if back_button is not None:
            back_button.on_click(lambda: ui.navigate.to("/main"))

    def edit_profile_page(self):
        """ Wire all interactive widgets on the profile editor page """
        super().edit_profile_page()

        current_profile = profile.get_profile_from_name(config.get_last_used_profile())
        if current_profile is None:
            ui.notify("Select a profile first !", type="negative")
            ui.navigate.to("/main")
            return

        name_input = find_element(ui.input, "Profile Name")
        version_select = find_element(ui.select, "Version")
        open_dir_button = find_element(ui.button, "Open Directory")
        delete_button = find_element(ui.button, "Delete Profile")
        save_button = find_element(ui.button, "Save")
        back_button = find_element(ui.button, "<- Back")

        if name_input is not None:
            name_input.set_value(current_profile.name)

        async def load_versions():
            versions = await run.io_bound(game.get_installed_and_available_versions, current_profile)
            if current_profile.version not in versions:
                versions.insert(0, current_profile.version)
            if version_select is not None and not version_select.is_deleted:
                version_select.set_options(versions)
                version_select.set_value(current_profile.version)

        def handle_open_dir():
            success, error_message = profile.open_directory(current_profile.name)
            if not success and error_message:
                ui.notify(error_message, type="negative")

        def handle_save():
            new_name = str(name_input.value or "").strip() if name_input is not None else ""
            new_version = version_select.value if version_select is not None else ""
            success, message = profile.edit_profile_data(current_profile.name, new_name, new_version)
            if success:
                ui.notify(message, type="positive")
                ui.navigate.to("/main")
            else:
                ui.notify(message, type="negative")

        with ui.dialog() as confirm_dialog, ui.card().classes("bg-[#0D0D0D] text-white border border-[#E57E16]"):
            ui.label(f"Are you sure you want to delete '{current_profile.name}' and all its data?")
            with ui.row().classes("w-full justify-end"):
                def confirm_delete():
                    confirm_dialog.close()
                    success, message = profile.delete_profile_data(current_profile.name)
                    if success:
                        ui.notify(message, type="positive")
                        ui.navigate.to("/main")
                    else:
                        ui.notify(message, type="negative")

                ui.button("Cancel", on_click=confirm_dialog.close)
                ui.button("Delete", on_click=confirm_delete)

        ui.timer(0.05, load_versions, once=True)

        if open_dir_button is not None:
            open_dir_button.on_click(handle_open_dir)
        if delete_button is not None:
            delete_button.on_click(confirm_dialog.open)
        if save_button is not None:
            save_button.on_click(handle_save)
        if back_button is not None:
            back_button.on_click(lambda: ui.navigate.to("/main"))

    def loading_page(self):
        """ Wire the loading screen and run the pending game download and launch pipeline """
        super().loading_page()

        status_label = find_element(ui.label, "Downloading game files ...")
        if status_label is not None:
            status_label.set_text(self.loading_status_text)

        async def run_pending_launch():
            is_integrated = self.pending_launch_integrated
            target_profile = self.pending_launch_profile
            self.pending_launch_integrated = False
            self.pending_launch_profile = None

            if not is_integrated and target_profile is None:
                ui.navigate.to("/main")
                return

            try:
                if is_integrated:
                    process = await run.io_bound(integrated.install_and_launch_integrated, self.current_account)
                    presence_text = f"Playing Integrated Modpack ({integrated.MC_VERSION} Fabric)"
                else:
                    process = await run.io_bound(game.install_and_launch_game, target_profile)
                    presence_text = f"Playing Minecraft {target_profile.version}"

                hide_window()
                discord.update_discord_presence(presence_text)
                await run.io_bound(game.wait_minecraft_process, process)
                show_window()
                discord.update_discord_presence("Idle")
                ui.navigate.to("/main")
            except Exception as error:
                show_window()
                discord.update_discord_presence("Idle")
                ui.notify(f"An error occurred while launching the game: {str(error)}", type="negative")
                ui.navigate.to("/main")

        ui.timer(0.1, run_pending_launch, once=True)
