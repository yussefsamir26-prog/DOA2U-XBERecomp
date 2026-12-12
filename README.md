# Dead or Alive 2 Ultimate - XBE Recomp

An unofficial native PC port of the original Xbox version of Dead or Alive 2 Ultimate, with extended graphics options and other enhancements.

This port was created using the [Xbox XBE Recomp](https://github.com/TGP482/XboxXBE-Recomp) tool.

> [!IMPORTANT]
> This branch (`dx11-sdk-update`) is the game's own code on top of the current Xbox XBE Recomp SDK (upstream commit `4a07436`, 30 November 2026), which has a Direct3D 11 renderer as well as Direct3D 12 and Vulkan. That is what makes it run on graphics cards without Direct3D 12, such as Intel HD 4000. See [Renderer](#renderer) for how to pick one, and [What changed on this branch](#what-changed-on-this-branch) for what it gives up.

> [!NOTE]
> This project does not include any game assets. You must provide the files from your own legally acquired copy of the game to install or build.

## Installation
This branch has no ready-made release: build it from source, see [Building](#building). The original project's downloads are on the [DOA2U-XBERecomp Releases](https://github.com/vini1264/DOA2U-XBERecomp/releases) page, and those builds are Direct3D 12 only.

- Put your game files in the `assets` folder. This can be an ISO, or the extracted data files.
- Run `DOA2U.exe`. The first start compiles the game's code for your PC, this only happens once.
- Recomp Settings can be adjusted in the in-game options menu while the game is running, or through the Settings overlay, which is opened with <kbd>F10</kbd> by default.
<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/136133c1-b925-4442-8bb9-7d047cbd1da0" />

## Screenshots

<table>
  <tr>
    <td><img src="https://github.com/user-attachments/assets/80c44eab-bd2a-4960-8fbe-76f32d0dc761"></td>
    <td><img src="https://github.com/user-attachments/assets/593dfe56-ab4e-4e4e-a780-00fe5c52d44d"></td>
  </tr>
</table>

## Features

### Display
- **Display Mode** - Switch between Fullscreen, Borderless and Windowed.
- **Resolution** - Lists every mode your monitor reports and defaults to your desktop resolution, replacing the original 640x480 resolution.
- **Render Resolution** - Renders the game at 25% to 400% of the output resolution, allowing supersampling or downscaling independent of the window size.
- **V-Sync** - Reduces screen tearing.
- **Renderer** - Draws with Direct3D 11, Direct3D 12 or Vulkan. Direct3D 11 is the default on this branch so older cards work; a renderer that cannot start falls back to one of the others.

### Graphics
- **Anisotropic Filtering** - Forces the selected anisotropic filtering level on all textures.

### Textures
- **Texture Replacement** - Replaces the game's textures with the .dds or .png images in the textures\replacement folder beside the exe.
- **Texture Dumping** - Saves every texture the game uses into the textures\dumps folder beside the exe.
- **Dump Format** - Choose between PNG or DDS, which keeps the original compression and mipmaps.

### Controller
- Supports Xbox, PlayStation and Switch controllers, with hot plugging and rumble.

### Miscellaneous
- **Boot Splash** - Place a `splash.png` (or `.bmp`) beside the exe to display a splash screen at launch.
- **Unlock secret characters** - Option to unlock Bayman, Hitomi and Tengu, located in Recomp Settings.

## Warning
Uncapping the framerate speeds up the game, so it's recommended to keep the framerate option at the default 60fps

## Renderer

How the game draws is the `renderer` key in `settings.toml` beside the executable, or the Renderer setting in the launcher:

- `d3d11` - Direct3D 11. The default on this branch, and what older cards need (Intel HD 4000, GeForce 400 series, Radeon HD 5000 series).
- `d3d12` - Direct3D 12. Usually the fastest on newer cards.
- `vulkan` - Vulkan 1.3.

A renderer that fails to start, or loses the GPU, gives way to one of the others, so a wrong value cannot leave the game unplayable.

## What changed on this branch

- The vendored `sdk/` was replaced with the current upstream SDK (commit `4a07436`), which adds the Direct3D 11 and Vulkan renderers.
- The game-specific fixes from this fork were re-applied on top of it: the D3D8 fixes for resources the title builds on its own stack, `PersistDisplay` handing back a saved front buffer, the `InsertCallback` callbacks, the report waiting a title polls for, DirectSound callbacks run while a swap blocks the title, fixed-function vertex blending and point sprite sizing, the signed bump map fix, the HDD cache file times and internal file information, a MAC address that stays the same per data folder (profile saves key off it), committed memory touched up front, controller-to-port mapping and rumble duration, and `--verbose` logging.
- **Dropped:** the fork's Direct3D 12 work (on-disk pipeline cache, asynchronous pipeline compilation, `pipeline_keys.bin`). Direct3D 12 here is upstream's: it works, it just compiles pipelines on first use.
- Not done here: no build has been run. It needs Visual Studio 2022 on Windows with the Clang and CMake components (see Building).

## System Requirements

### Minimum
- **OS**
  - Windows 10 64-bit
- **CPU** with 2 cores and support for SSE4.2 and POPCNT
  - Intel Nehalem (Intel Core 1st Generation)
  - AMD Bulldozer (AMD FX series)
- **GPU** with support for Direct3D 11 (feature level 11_0), and a driver that reports it
  - Intel HD Graphics 4000 (Ivy Bridge)
  - NVIDIA GeForce GTX 400 series
  - AMD Radeon HD 5000 series
- **Memory**
  - 4 GB
- **Storage**
  - 4 GB for the game files and saves

## Building

### 1. Clone the Repository
Clone this repository using [Git](https://git-scm.com/).

### 2. Add the Required Game Files
Place your extracted game data files in the `assets` folder. `DOA2.xbe` must be there, with the game's folders beside it.

### 3. Install Dependencies
Install Visual Studio 2022 with **Desktop development with C++**, **C++ Clang tools for Windows** and **C++ CMake tools for Windows** (`build.bat` offers to add the last two).

### 4. Build the Project
Run `build.bat`. The first build recompiles the game and takes a while. The exe is written to `out\build\release`.

## Credits

- [Xbox XBE Recomp](https://github.com/TGP482/XboxXBE-Recomp), the recompiler and runtime this is built on.
- [XenonRecomp](https://github.com/hedge-dev/XenonRecomp) for the overridable function layout and instruction hooks.
- [Zydis](https://github.com/zyantific/zydis) for decoding x86 instructions, [toml++](https://github.com/marzer/tomlplusplus) for the configs, [Dear ImGui](https://github.com/ocornut/imgui) for the settings overlay and [SDL](https://github.com/libsdl-org/SDL) for the window, input and controllers.

## Compile check

`.github/workflows/compile-check.yml` type checks the SDK runtime and the game's `src` on a Windows runner with clang, which catches compile errors in the merge without needing the game's files. It is not a build: the exe has to be built on a PC with the game's own `DOA2.xbe`, because the game's code is recompiled from it.
