## 🏵️ Kanoite Launcher : _Formerly Astro Launcher 2_

<p align="center">
  <img src="app/assets/logo.png" alt="Kanoite Launcher Logo" width="180" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Minecraft-Any%20Version-blue?style=for-the-badge&logo=minecraft&logoColor=white" alt="Minecraft Version" />
  <img src="https://img.shields.io/badge/Status-In%20Development-success?style=for-the-badge" alt="Status" />
</p>

## 📖 Overview
A minecraft launcher written in python. It can run any version of the game, whether vanilla or modded.
The software is made to separate profiles made by the player. To make it simple, when you want to launch the game, you first need to create a profile with a name and a version. When this is done, you can launch it and all files will be isolated from your others profiles. If you use different texture packs or mods in different versions, every world is only accessible from the profile you used to create it.

## 📜 Features
| Feature | Implementation |
| :--- | :--- |
| **GUI** | ✅ |
| **Profiles** | ✅ |
| **Profiles Data Isolation** | ✅ |
| **Microsoft Authentication** | ✅ |
| **Customizable settings** | ✅ |
| **Discord Rich Presence** | ✅ |

## 📦 Installation

> [!TIP]
> **Looking for the easiest way to install Kanoite Launcher?**
> Before trying to compile the project yourself, you can simply download and run the ready-to-use installer directly from the [**Releases**](https://github.com/Aurele879/Kanoite-Launcher/releases) section!

### Build from Source

If you prefer to build the launcher yourself as a standalone Windows executable:

#### 1. Prerequisites
- **[Python 3.10+](https://www.python.org/downloads/)** (tested with Python 3.12) — make sure to check **"Add Python to PATH"** during installation.
- **Microsoft Edge WebView2 Runtime** (pre-installed on Windows 10/11, used by the native window).

#### 2. Install Dependencies
Clone the repository, open a terminal in the project root folder, and install the required `pip` modules:

```bash
pip install nicegui pywebview minecraft-launcher-lib requests pypresence pyinstaller
```

#### 3. Build the Standalone Executable (One-Dir)
Run the following PyInstaller command from the project root directory to generate a self-contained `--onedir` build that works on **any Windows machine, even without Python installed**:

```bash
pyinstaller --onedir --windowed --noconfirm --clean --contents-directory "." --name "launcher" --icon "app/assets/icon.ico" --paths "app" --add-data "app/assets;assets" --collect-all nicegui --collect-all webview --collect-all pythonnet --collect-all clr_loader --collect-all minecraft_launcher_lib --collect-all certifi --collect-submodules uvicorn --hidden-import pypresence app/main.py
```

#### 4. Output Folder Structure
The `--add-data "app/assets;assets"` flag automatically copies the `assets/` folder alongside `launcher.exe` in `dist/launcher/` (no manual copy needed).

*(The `data/`, `game/`, and `integrated_game/` folders are created automatically on first launch — copy your existing ones next to the `.exe` only if you want to migrate your profiles and settings.)*

Your final distribution folder should look like this:

```text
dist/launcher/
├── launcher.exe
├── assets/
│   ├── bg.png
│   ├── icon.ico
│   ├── integrated.mrpack
│   └── logo.png
└── (bundled Python runtime & library files)
```

> [!IMPORTANT]
> To run the launcher on another computer without Python, copy or zip the **entire** `dist/launcher/` folder (not just `launcher.exe`).

## 📔 Versions History

The launcher has evolved a lot since its creation. Although there was no mention of it, I followed a plan in my head, and here it is !

### Alpha
☑️ 0.1, 0.2, 0.3 : Added the profiling system on Astro Launcher's codebase

### Releases
☑️ Initial Release (1.0): Fixed bugs, added downloading label

☑️ The Revamp Update (1.1) : First refactoring, fixed bugs, GUI improvements

☑️ The Control Update (1.2) : Added RAM selection options, fixed bugs

☑️ The Necessary Update (1.3) : Total refactor to separate jobs

☑️The Microsoft Update (2.0 / 2.1) : Added turnkey official Microsoft account authentication (OAuth2 Device Code Flow, token refresh, Xbox Live & Minecraft Services integration)

☑️ The Overhaul Update (3.0) : Major Refactor, changed GUI library, bugfixes, new integrated profile with a custom modpack.
