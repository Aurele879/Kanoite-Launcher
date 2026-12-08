from nicegui import ui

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

ui.run()