from nicegui import ui



@ui.page('/main')
def main_page():
    with ui.card().classes('fixed bottom-0 left-0 right-0 w-full bg-gray-800 text-white p-4'):

        # Ligne principale : groupe de gauche d'un côté, groupe de droite de l'autre
        with ui.row().classes('w-full justify-between items-center'):
            
            # Groupe de gauche
            with ui.row().classes('items-center'):
                ui.button('Play')
                ui.button('Settings')
                ui.checkbox('Integrated Profile')

            # Groupe de droite
            with ui.row().classes('items-center'):
                ui.button('+')  # à gauche des deux suivants
                with ui.column():  # empile les deux boutons sur la même position X
                    ui.dropdown_button('Select a Profile')
                    ui.button('Edit Profile').classes('w-full')


@ui.page('/settings')
def main_page():
    with ui.card().classes():
        with ui.row().classes('items-center'):
            with ui.column():
                ui.checkbox('Demo Mode')
                ui.input('Custom Java Path : ')
                ui.button('Open Game Files')
                ui.button('<- Back')


@ui.page('/login')
def main_page():
    with ui.card().classes():
        with ui.row().classes('items-center'):
            with ui.column():
                ui.button('Login')

@ui.page('/code')
def main_page():
    with ui.card().classes():
        with ui.row().classes('items-center'):
            with ui.column():
                ui.button('Login')
ui.run()