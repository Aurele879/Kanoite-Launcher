from pathlib import Path
import threading
import webbrowser
from nicegui import app, run, ui
from core import auth, config, discord, game, integrated, profile

app.add_static_files("/assets", str(Path(__file__).resolve().parent.parent / "assets"))


"""
=== WINDOW HELPERS ===
"""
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
=== NICEGUI LAUNCHER UI ===
"""
class LauncherGUI:
    """ Manage NiceGUI routes, shared launcher state, authentication, and background tasks """

    def __init__(self):
        """ Initialize shared launcher state and register all NiceGUI page routes """
        self.current_account = None
        self._needs_silent_refresh = False
        self.pending_launch_profile = None
        self.pending_launch_integrated = False
        self.pending_mod_version = None
        self.pending_task = None
        self._pending_notifications = []
        self.loading_status_text = "Downloading game files ..."
        self.stop_auth_event = threading.Event()
        self.auth_in_progress = False
        self.current_verification_uri = "https://www.microsoft.com/link"

        app.on_exception(self._handle_unexpected_exception)

        ui.page("/")(self.index_page)
        ui.page("/main")(self.main_page)
        ui.page("/settings")(self.settings_page)
        ui.page("/login")(self.login_page)
        ui.page("/create-profile")(self.create_profile_page)
        ui.page("/edit-profile")(self.edit_profile_page)
        ui.page("/mod-version")(self.mod_a_version_page)
        ui.page("/loading")(self.loading_page)
        ui.page("/loading-bis")(self.loading_page_bis)

    def _handle_unexpected_exception(self, error: Exception):
        """ Display a notification when an unhandled UI exception occurs instead of failing silently """
        try:
            ui.notify(f"Unexpected error: {error}", type="negative")
        except Exception:
            pass

    def queue_notification(self, message: str, notification_type: str = "info"):
        """ Queue a toast notification to be displayed after the next page navigation completes """
        if message:
            self._pending_notifications.append((str(message), notification_type))

    def notify_and_navigate(self, target_path: str, message: str = None, notification_type: str = "info"):
        """ Queue an optional flash notification and navigate to target_path without losing the toast """
        if message:
            self.queue_notification(message, notification_type)
        ui.navigate.to(target_path)

    def _flush_notifications(self):
        """ Render any queued flash notifications on the newly loaded page """
        if not self._pending_notifications:
            return

        queued = list(self._pending_notifications)
        self._pending_notifications.clear()

        def display_queued():
            for message, notification_type in queued:
                try:
                    ui.notify(message, type=notification_type)
                except Exception:
                    pass

        ui.timer(0.1, display_queued, once=True)

    def _apply_theme(self, with_bg: bool = False):
        """ Apply dark theme, primary accent color, optional background image, and queued toasts """
        ui.dark_mode(True)
        ui.colors(primary="#E57E16")
        style = "background-color: #171717; color: #FFFFFF;"
        if with_bg:
            style += (
                " background-image: url('/assets/bg.png');"
                " background-size: cover; background-position: center; background-repeat: no-repeat;"
            )
        ui.query("body").style(style)
        self._flush_notifications()

    def _render_loading_card(self, status_text: str):
        """ Render the bottom status bar and indeterminate progress indicator used by loading pages """
        with ui.card().classes("fixed bottom-0 left-0 right-0 h-28 bg-[#171717] p-4 justify-center"):
            ui.label(status_text)
            ui.linear_progress(show_value=False).props("indeterminate")

    def _schedule_silent_refresh(self):
        """ Refresh Microsoft credentials asynchronously on the active page context """
        if not self.current_account:
            return
        refresh_token = self.current_account.get("refresh_token", "")
        if not refresh_token:
            auth.remove_account()
            self.current_account = None
            self.notify_and_navigate("/login", "Session expired. Please sign in again.", "warning")
            return

        client = ui.context.client

        async def silent_refresh():
            try:
                self.current_account = await run.io_bound(auth.refresh_account_token, refresh_token)
            except auth.SessionExpiredError:
                auth.remove_account()
                self.current_account = None
                self.queue_notification("Session expired. Please sign in again.", "warning")
                try:
                    with client:
                        ui.navigate.to("/login")
                except Exception:
                    pass
            except Exception:
                # Ignore transient network or server errors so offline users remain signed in locally
                pass

        ui.timer(0.1, silent_refresh, once=True)

    def index_page(self):
        """ Handle automatic sign-in on startup and redirect to the appropriate page """
        account = auth.load_account()
        if account:
            self.current_account = account
            self._needs_silent_refresh = True
            ui.navigate.to("/main")
        else:
            ui.navigate.to("/login")

    def main_page(self):
        """ Render the main launcher dashboard with play controls, profile selector, and logout """
        self._apply_theme(with_bg=True)

        if self._needs_silent_refresh:
            self._needs_silent_refresh = False
            self._schedule_silent_refresh()

        profile_names = profile.get_profile_list_by_name()
        selected_name = config.get_last_used_profile()
        if selected_name not in profile_names:
            selected_name = profile_names[0] if profile_names else "none"
            config.set_last_used_profile(selected_name)

        def format_profile_label(name):
            return name[:10] + "..." if len(name) > 10 else name

        def handle_play():
            if not self.current_account:
                self.current_account = auth.load_account()
                if not self.current_account:
                    self.notify_and_navigate("/login", "Please connect to your Microsoft account first.", "negative")
                    return

            if config.get_integrated_profile():
                self.pending_launch_profile = None
                self.pending_launch_integrated = True
                self.loading_status_text = (
                    f"Preparing and launching Integrated Profile ({integrated.MC_VERSION} Fabric)..."
                )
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

            try:
                options = game.get_options(self.current_account, game_directory=selected_profile.profile_directory)
            except Exception as error:
                ui.notify(str(error), type="negative")
                return

            selected_profile.set_options(options)
            self.pending_launch_integrated = False
            self.pending_launch_profile = selected_profile
            self.loading_status_text = (
                f"Preparing and launching {selected_profile.name} ({selected_profile.version})..."
            )
            ui.navigate.to("/loading")

        def handle_edit_profile():
            active_name = config.get_last_used_profile()
            if active_name == "none" or profile.get_profile_from_name(active_name) is None:
                ui.notify("Select a profile first !", type="negative")
                return
            self.pending_mod_version = None
            ui.navigate.to("/edit-profile")

        def handle_logout():
            auth.remove_account()
            self.current_account = None
            self.notify_and_navigate("/login", "Logged out.", "info")

        def update_profile_controls_state(is_integrated):
            for widget in (add_profile_button, profiles_dropdown, edit_profile_button):
                if is_integrated:
                    widget.disable()
                else:
                    widget.enable()

        def on_integrated_change(event):
            is_integrated = bool(event.value)
            config.set_integrated_profile(is_integrated)
            update_profile_controls_state(is_integrated)

        initial_integrated = config.get_integrated_profile()

        with ui.card().classes("fixed bottom-0 left-0 right-0 h-28 bg-[#171717] p-4 justify-center rounded-t-xl rounded-b-none"):
            with ui.row().classes("w-full justify-between items-center"):
                with ui.row().classes("items-center"):
                    ui.button("Play", on_click=handle_play)
                    ui.button("Settings", on_click=lambda: ui.navigate.to("/settings"))
                    ui.checkbox("Integrated Profile", value=initial_integrated, on_change=on_integrated_change)

                with ui.column().classes("gap-2"):
                    with ui.row().classes("items-center w-full gap-2"):
                        add_profile_button = ui.button("+", on_click=lambda: ui.navigate.to("/create-profile"))
                        dropdown_label = format_profile_label(selected_name) if selected_name != "none" else "Select a Profile"
                        profiles_dropdown = ui.dropdown_button(dropdown_label).classes("w-44")

                        def select_profile(name):
                            config.set_last_used_profile(name)
                            profiles_dropdown.set_text(format_profile_label(name))

                        with profiles_dropdown:
                            if profile_names:
                                for name in profile_names:
                                    ui.item(name, on_click=lambda n=name: select_profile(n))
                            else:
                                ui.item("No profiles available").props("disable")

                    edit_profile_button = ui.button("Edit Profile", on_click=handle_edit_profile).classes("w-full")

        update_profile_controls_state(initial_integrated)

        with ui.card().classes("fixed top-4 right-0 bg-[#171717] rounded-l-lg rounded-r-none p-2 shadow-lg"):
            ui.button("Logout", color="red", on_click=handle_logout)

    def settings_page(self):
        """ Render global launcher settings (Demo Mode, Custom Java Path, and game directory access) """
        self._apply_theme()

        def handle_open_files():
            if config.get_integrated_profile():
                success, error_message = profile.open_directory(custom_directory=integrated.INTEGRATED_DIR)
            else:
                success, error_message = profile.open_directory(config.get_last_used_profile())
            if not success and error_message:
                ui.notify(error_message, type="negative")

        with ui.card().props("flat").classes("fixed inset-0 w-full h-full bg-[#171717] p-6 items-center justify-center gap-4"):
            ui.label("Settings").classes("text-4xl font-bold mb-4")
            with ui.column().classes("w-full max-w-md items-center gap-3"):
                ui.checkbox(
                    "Demo Mode",
                    value=config.get_demo_mode(),
                    on_change=lambda e: config.set_demo_mode(e.value),
                ).classes("w-full")
                ui.input(
                    "Custom Java Path : ",
                    value=config.get_custom_java_path(),
                    on_change=lambda e: config.set_custom_java_path(e.value),
                ).classes("w-full")
                ui.button("Open Game Files", on_click=handle_open_files).classes("w-full")
                ui.button("<- Back", on_click=lambda: ui.navigate.to("/main")).classes("w-full")

    def login_page(self):
        """ Render the Microsoft OAuth2 Device Code login screen """
        self._apply_theme()

        def set_status(message):
            if not status_label.is_deleted:
                status_label.set_text(message)

        def copy_device_code():
            if code_display.text == "----":
                ui.notify("Click 'Get Code' first to generate a login code.", type="warning")
                return
            ui.clipboard.write(code_display.text)
            ui.notify("Code copied!", type="info")

        async def start_microsoft_login():
            self.stop_auth_event.set()
            self.stop_auth_event = threading.Event()
            current_event = self.stop_auth_event
            self.auth_in_progress = True

            get_code_button.disable()
            set_status("Connecting to Microsoft services...")

            try:
                device_data = await run.io_bound(auth.request_device_code)
                if current_event.is_set():
                    return

                user_code = device_data["user_code"]
                device_code = device_data["device_code"]
                self.current_verification_uri = device_data.get("verification_uri", "https://www.microsoft.com/link")
                interval = device_data.get("interval", 5)
                expires_in = device_data.get("expires_in", 900)

                if not code_display.is_deleted:
                    code_display.set_text(user_code)
                if not get_code_button.is_deleted:
                    get_code_button.enable()
                set_status(f"Enter this code on {self.current_verification_uri}")
                ui.notify(f"Verification code: {user_code}", type="info")
                webbrowser.open(self.current_verification_uri)

                token_data = await run.io_bound(
                    auth.poll_device_token,
                    device_code,
                    interval,
                    expires_in,
                    current_event,
                )

                if current_event.is_set() or token_data is None:
                    return

                account = await run.io_bound(
                    auth.complete_login_with_token,
                    token_data["access_token"],
                    token_data.get("refresh_token", ""),
                    set_status,
                )

                auth.save_account(account)
                self.current_account = account
                self.auth_in_progress = False
                self.notify_and_navigate("/main", f"Welcome, {account['name']}!", "positive")
            except Exception as error:
                if current_event.is_set():
                    return
                self.auth_in_progress = False
                if not get_code_button.is_deleted:
                    get_code_button.enable()
                set_status("Authentication failed. Please try again.")
                ui.notify(str(error), type="negative")

        async def handle_login_click():
            if self.auth_in_progress:
                webbrowser.open(self.current_verification_uri)
                ui.notify("Complete the sign-in in your browser.", type="info")
            else:
                await start_microsoft_login()

        with ui.card().props("flat").classes("fixed inset-0 w-full h-full bg-[#171717] p-6 items-center justify-center gap-4"):
            ui.label("Welcome !").classes("text-4xl font-bold mb-2")
            status_label = ui.label("Please enter your code to login.").classes("text-base text-gray-300 mb-4")
            with ui.column().classes("w-full max-w-md items-center gap-3"):
                with ui.row().classes("w-full items-center gap-2"):
                    code_display = ui.label("----").classes(
                        "flex-1 text-center font-mono text-xl tracking-widest bg-[#262626] px-4 py-2 rounded"
                    )
                    ui.button(icon="content_copy", on_click=copy_device_code).props("outline").tooltip("Copy code")
                get_code_button = ui.button("Get Code", on_click=start_microsoft_login).classes("w-full")
                ui.button("Login", on_click=handle_login_click).classes("w-full")

    def create_profile_page(self):
        """ Render the profile creation form and asynchronously load official Minecraft versions """
        self._apply_theme()

        async def load_versions():
            versions = await run.io_bound(game.get_available_versions)
            if version_select.is_deleted:
                return
            version_select.set_options(versions)
            if versions:
                version_select.set_value(versions[0])
            else:
                create_button.disable()
                ui.notify(
                    "Unable to fetch Minecraft versions. Connect to the internet to create a new profile.",
                    type="warning",
                )

        def handle_create():
            profile_name = str(name_input.value or "").strip()
            selected_version = version_select.value or ""
            success, message = profile.create_profile_data(profile_name, selected_version)
            if success:
                self.notify_and_navigate("/main", message, "positive")
            else:
                ui.notify(message, type="negative")

        with ui.card().props("flat").classes("fixed inset-0 w-full h-full bg-[#171717] p-6 items-center justify-center gap-4"):
            ui.label("New Profile").classes("text-4xl font-bold mb-4")
            with ui.column().classes("w-full max-w-md items-center gap-3"):
                name_input = ui.input("Profile Name").classes("w-full")
                version_select = ui.select([], label="Version").classes("w-full")
                with ui.row().classes("w-full items-center justify-center gap-2"):
                    create_button = ui.button("Create", on_click=handle_create).classes("flex-1")
                    ui.button("<- Back", on_click=lambda: ui.navigate.to("/main")).classes("flex-1")

        ui.timer(0.05, load_versions, once=True)

    def edit_profile_page(self):
        """ Render the profile editor with version selector, modloader entry point, and delete dialog """
        self._apply_theme()

        current_profile = profile.get_profile_from_name(config.get_last_used_profile())
        if current_profile is None:
            self.notify_and_navigate("/main", "Select a profile first !", "negative")
            return

        async def load_versions():
            versions = await run.io_bound(game.get_installed_and_available_versions, current_profile)
            if version_select.is_deleted:
                return

            selected_value = current_profile.version
            if selected_value not in versions:
                is_broken_modded = game.is_modded_version(selected_value, current_profile.profile_directory)
                if is_broken_modded:
                    ui.notify(
                        f"Saved version '{selected_value}' is incomplete or corrupted. Please select a valid version.",
                        type="warning",
                    )
                    selected_value = versions[0] if versions else ""
                else:
                    versions.insert(0, selected_value)

            if not versions:
                ui.notify(
                    "Offline mode: no installed versions found for this profile.",
                    type="warning",
                )

            version_select.set_options(versions)
            if selected_value:
                version_select.set_value(selected_value)

        def handle_modify_version():
            selected_version = str(version_select.value or current_profile.version or "").strip()
            if not selected_version:
                ui.notify("Please select a Minecraft version first.", type="negative")
                return

            if game.is_modded_version(selected_version, current_profile.profile_directory):
                ui.notify(
                    f"Version '{selected_version}' already uses a modloader. Select a vanilla Minecraft version first.",
                    type="warning",
                )
                return

            new_name = str(name_input.value or "").strip()
            if new_name != current_profile.name:
                success, message = profile.edit_profile_data(current_profile.name, new_name, selected_version)
                if not success:
                    ui.notify(message, type="negative")
                    return

            self.pending_mod_version = selected_version
            ui.navigate.to("/mod-version")

        def handle_open_dir():
            success, error_message = profile.open_directory(current_profile.name)
            if not success and error_message:
                ui.notify(error_message, type="negative")

        def handle_save():
            new_name = str(name_input.value or "").strip()
            new_version = version_select.value or ""
            success, message = profile.edit_profile_data(current_profile.name, new_name, new_version)
            if success:
                self.pending_mod_version = None
                self.notify_and_navigate("/main", message, "positive")
            else:
                ui.notify(message, type="negative")

        with ui.dialog() as confirm_dialog, ui.card().classes("bg-[#0D0D0D] text-white border border-[#E57E16]"):
            ui.label(f"Are you sure you want to delete '{current_profile.name}' and all its data?")
            with ui.row().classes("w-full justify-end"):
                def confirm_delete():
                    confirm_dialog.close()
                    success, message = profile.delete_profile_data(current_profile.name)
                    if success:
                        self.pending_mod_version = None
                        self.notify_and_navigate("/main", message, "positive")
                    else:
                        ui.notify(message, type="negative")

                ui.button("Cancel", on_click=confirm_dialog.close)
                ui.button("Delete", on_click=confirm_delete)

        with ui.card().props("flat").classes("fixed inset-0 w-full h-full bg-[#171717] p-6 items-center justify-center gap-4"):
            ui.label("Edit Profile").classes("text-4xl font-bold mb-4")
            with ui.column().classes("w-full max-w-md items-center gap-3"):
                name_input = ui.input("Profile Name", value=current_profile.name).classes("w-full")
                version_select = ui.select([], label="Version").classes("w-full")
                ui.button("Modify this version", on_click=handle_modify_version).classes("w-full")
                ui.button("Open Directory", on_click=handle_open_dir).classes("w-full")
                ui.button("Delete Profile", on_click=confirm_dialog.open).classes("w-full")
                with ui.row().classes("w-full items-center justify-center gap-2"):
                    ui.button("Save", on_click=handle_save).classes("flex-1")
                    ui.button("<- Back", on_click=lambda: ui.navigate.to("/main")).classes("flex-1")

        ui.timer(0.05, load_versions, once=True)

    def mod_a_version_page(self):
        """ Render modloader selection (Forge, Fabric, NeoForge) for the active vanilla version """
        self._apply_theme()

        current_profile = profile.get_profile_from_name(config.get_last_used_profile())
        if current_profile is None:
            self.notify_and_navigate("/main", "Select a profile first !", "negative")
            return

        target_version = (self.pending_mod_version or current_profile.version or "").strip()
        if not target_version or game.is_modded_version(target_version, current_profile.profile_directory):
            self.pending_mod_version = None
            self.notify_and_navigate(
                "/edit-profile",
                f"Version '{target_version}' already uses a modloader. Select a vanilla Minecraft version first.",
                "warning",
            )
            return

        def handle_select_loader(loader_id, loader_label):
            active_profile = profile.get_profile_from_name(config.get_last_used_profile())
            if active_profile is None:
                self.notify_and_navigate("/main", "Selected profile could not be found.", "negative")
                return
            self.pending_mod_version = None
            self.start_loading_task(
                "/edit-profile",
                f"Installing {loader_label} for Minecraft {target_version}...",
                game.install_modloader,
                active_profile,
                loader_id,
                target_version,
            )

        with ui.card().props("flat").classes("fixed inset-0 w-full h-full bg-[#171717] p-6 items-center justify-center gap-4"):
            ui.label("Select a modloader").classes("text-4xl font-bold mb-1")
            ui.label(f"Target version: Minecraft {target_version}").classes("text-sm text-gray-400 mb-3")
            with ui.column().classes("w-full max-w-md items-center gap-3"):
                ui.button("Forge", on_click=lambda: handle_select_loader("forge", "Forge")).classes("w-full")
                ui.button("Fabric", on_click=lambda: handle_select_loader("fabric", "Fabric")).classes("w-full")
                ui.button("NeoForge", on_click=lambda: handle_select_loader("neoforge", "NeoForge")).classes("w-full")
                ui.button("<- Back", on_click=lambda: ui.navigate.to("/edit-profile")).classes("w-full")

    def start_loading_task(self, origin: str, text: str, task, *args):
        """ Navigate to /loading-bis and run task(*args) asynchronously in the background """
        self.pending_task = (origin, text, task, args)
        ui.navigate.to("/loading-bis")

    def loading_page_bis(self):
        """ Execute a generic background installation task and return to its origin page """
        self._apply_theme(with_bg=True)

        if self.pending_task is None:
            ui.navigate.to("/main")
            return

        origin, text, task, args = self.pending_task
        self.pending_task = None

        self._render_loading_card(text)

        async def run_task():
            try:
                result = await run.io_bound(task, *args)
                message = str(result) if isinstance(result, str) and result else "Done!"
                self.queue_notification(message, "positive")
            except Exception as error:
                self.queue_notification(f"Error: {error}", "negative")
            finally:
                ui.navigate.to(origin)

        ui.timer(0.1, run_task, once=True)

    def loading_page(self):
        """ Install or verify game files, launch Minecraft, hide the launcher, and monitor exit status """
        self._apply_theme(with_bg=True)
        self._render_loading_card(self.loading_status_text)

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
                    process = await run.io_bound(game.install_and_launch_game, target_profile, self.current_account)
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
                self.notify_and_navigate("/main", f"Unable to launch Minecraft: {error}", "negative")

        ui.timer(0.1, run_pending_launch, once=True)
