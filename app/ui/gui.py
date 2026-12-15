from pathlib import Path
from nicegui import app, ui

app.add_static_files('/assets', str(Path(__file__).resolve().parent.parent / 'assets'))

class GUI:
    def __init__(self):
        ui.page('/main')(self.main_page)
        ui.page('/settings')(self.settings_page)
        ui.page('/login')(self.login_page)
        ui.page('/create-profile')(self.create_profile_page)
        ui.page('/edit-profile')(self.edit_profile_page)
        ui.page('/loading')(self.loading_page)

    def _apply_theme(self, with_bg: bool = False):
        ui.dark_mode(True)
        ui.colors(primary='#E57E16')
        style = 'background-color: #0D0D0D; color: #FFFFFF;'
        if with_bg:
            style += " background-image: url('/assets/bg.png'); background-size: cover; background-position: center; background-repeat: no-repeat;"
        ui.query('body').style(style)

    def main_page(self):
        self._apply_theme(with_bg=True)
        with ui.card().classes('fixed bottom-0 left-0 right-0 w-full h-28 bg-[#0D0D0D] text-white p-4 justify-center'):

            with ui.row().classes('w-full justify-between items-center'):
                with ui.row().classes('items-center'):
                    ui.button('Play')
                    ui.button('Settings')
                    ui.checkbox('Integrated Profile')

                with ui.row().classes('items-center'):
                    ui.button('+')
                    with ui.column():
                        ui.dropdown_button('Select a Profile')
                        ui.button('Edit Profile').classes('w-full')


    def settings_page(self):
        self._apply_theme()
        with ui.card().classes('bg-[#0D0D0D] text-white border border-[#E57E16]'):
            with ui.row().classes('items-center'):
                with ui.column():
                    ui.checkbox('Demo Mode')
                    ui.input('Custom Java Path : ')
                    ui.button('Open Game Files')
                    ui.button('<- Back')


    def login_page(self):
        self._apply_theme()
        with ui.card().classes('bg-[#0D0D0D] text-white border border-[#E57E16]'):
            with ui.label('Welcome !'):
                ui.label('Please enter your code to login.')
            with ui.row().classes('items-center'):
                with ui.column():
                    ui.input('Code')
                    ui.button('Get Code')
                    ui.button('Login')

    def create_profile_page(self):
        self._apply_theme()
        with ui.card().classes('bg-[#0D0D0D] text-white border border-[#E57E16]'):
            ui.label('New Profile')
            with ui.row().classes('items-center'):
                with ui.column():
                    ui.input('Profile Name')
                    ui.select([], label='Version')
                    with ui.row().classes('items-center'):
                        ui.button('Create')
                        ui.button('<- Back')

    def edit_profile_page(self):
        self._apply_theme()
        with ui.card().classes('bg-[#0D0D0D] text-white border border-[#E57E16]'):
            ui.label('Edit Profile')
            with ui.row().classes('items-center'):
                with ui.column():
                    ui.input('Profile Name')
                    ui.select([], label='Version')
                    ui.button('Open Directory')
                    ui.button('Delete Profile')
                    with ui.row().classes('items-center'):
                        ui.button('Save')
                        ui.button('<- Back')

    def loading_page(self):
        self._apply_theme(with_bg=True)
        with ui.card().classes('fixed bottom-0 left-0 right-0 w-full h-28 bg-[#0D0D0D] text-white p-4 justify-center'):
            ui.label('Downloading game files ...')
            ui.linear_progress(show_value=False).props('indeterminate')

if __name__ in {'__main__', '__mp_main__'}:
    GUI()
    ui.run()