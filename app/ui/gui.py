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
        style = 'background-color: #171717; color: #FFFFFF;'
        if with_bg:
            style += " background-image: url('/assets/bg.png'); background-size: cover; background-position: center; background-repeat: no-repeat;"
        ui.query('body').style(style)

    def main_page(self):
        self._apply_theme(with_bg=True)
        with ui.card().classes('fixed bottom-0 left-0 right-0 h-28 bg-[#171717] p-4 justify-center rounded-t-xl rounded-b-none'):

            with ui.row().classes('w-full justify-between items-center'):
                with ui.row().classes('items-center'):
                    ui.button('Play')
                    ui.button('Settings')
                    ui.checkbox('Integrated Profile')

                with ui.column().classes('gap-2'):
                    with ui.row().classes('items-center w-full gap-2'):
                        ui.button('+')
                        ui.dropdown_button('Select a Profile').classes('w-44')
                    ui.button('Edit Profile').classes('w-full')

        with ui.card().classes('fixed top-4 right-0 bg-[#171717] rounded-l-lg rounded-r-none p-2 shadow-lg'):
            ui.button('Logout', color='red')


    def settings_page(self):
        self._apply_theme()
        with ui.card().props('flat').classes('fixed inset-0 w-full h-full bg-[#171717] p-6 items-center justify-center gap-4'):
            ui.label('Settings').classes('text-4xl font-bold mb-4')
            with ui.column().classes('w-full max-w-md items-center gap-3'):
                ui.checkbox('Demo Mode').classes('w-full')
                ui.input('Custom Java Path : ').classes('w-full')
                ui.button('Open Game Files').classes('w-full')
                ui.button('<- Back').classes('w-full')


    def login_page(self):
        self._apply_theme()
        with ui.card().props('flat').classes('fixed inset-0 w-full h-full bg-[#171717] p-6 items-center justify-center gap-4'):
            ui.label('Welcome !').classes('text-4xl font-bold mb-2')
            ui.label('Please enter your code to login.').classes('text-base text-gray-300 mb-4')
            with ui.column().classes('w-full max-w-md items-center gap-3'):
                with ui.row().classes('w-full items-center gap-2'):
                    code_display = ui.label('----').classes('flex-1 text-center font-mono text-xl tracking-widest bg-[#262626] px-4 py-2 rounded')
                    ui.button(
                        icon='content_copy',
                        on_click=lambda: (ui.clipboard.write(code_display.text), ui.notify('Code copied!')),
                    ).props('outline').tooltip('Copy code')
                ui.button('Get Code').classes('w-full')
                ui.button('Login').classes('w-full')

    def create_profile_page(self):
        self._apply_theme()
        with ui.card().props('flat').classes('fixed inset-0 w-full h-full bg-[#171717] p-6 items-center justify-center gap-4'):
            ui.label('New Profile').classes('text-4xl font-bold mb-4')
            with ui.column().classes('w-full max-w-md items-center gap-3'):
                ui.input('Profile Name').classes('w-full')
                ui.select([], label='Version').classes('w-full')
                with ui.row().classes('w-full items-center justify-center gap-2'):
                    ui.button('Create').classes('flex-1')
                    ui.button('<- Back').classes('flex-1')

    def edit_profile_page(self):
        self._apply_theme()
        with ui.card().props('flat').classes('fixed inset-0 w-full h-full bg-[#171717] p-6 items-center justify-center gap-4'):
            ui.label('Edit Profile').classes('text-4xl font-bold mb-4')
            with ui.column().classes('w-full max-w-md items-center gap-3'):
                ui.input('Profile Name').classes('w-full')
                ui.select([], label='Version').classes('w-full')
                ui.button('Open Directory').classes('w-full')
                ui.button('Delete Profile').classes('w-full')
                with ui.row().classes('w-full items-center justify-center gap-2'):
                    ui.button('Save').classes('flex-1')
                    ui.button('<- Back').classes('flex-1')

    def loading_page(self):
        self._apply_theme(with_bg=True)
        with ui.card().classes('fixed bottom-0 left-0 right-0 h-28 bg-[#171717] p-4 justify-center'):
            ui.label('Downloading game files ...')
            ui.linear_progress(show_value=False).props('indeterminate')

if __name__ in {'__main__', '__mp_main__'}:
    GUI()
    ui.run()