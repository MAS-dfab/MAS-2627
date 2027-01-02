# AI setup: Lenovo Legion 5 15AHP10

Last revised 2 January 2027. Based on public sources and the checks listed below. Items marked (test) still need confirming on the machine.

**Hardware:** Ryzen 7 260, 32 GB RAM, RTX 5050 Laptop 8 GB, Radeon 780M, Windows

**Tools:** Rhino 8 / Grasshopper, LAMCP, VS Code, Claude Code, Ollama

## Status

| Item | State |
|---|---|
| Ollama installed, `qwen3.5:9b` downloaded | Done, 2 January 2027 |
| `qwen-local` created from the Modelfile | Done, 2 January 2027 |
| Rhino runs on the NVIDIA card | Confirmed, 2 January 2027 |
| Four `OLLAMA_` settings active | **To check:** `Get-ChildItem Env:OLLAMA*` |
| 16K context active and fits beside Rhino | **To check:** section 3 |
| Ollama extension in VS Code | Optional, after the two checks above |
| `uv`, LAMCP bridge and Claude Code connection | **To check:** section 6 |

Until the settings check passes, don't assume Ollama's cloud features are switched off.

## 1. Who does what

| Work | Tool |
|---|---|
| Grasshopper canvas through LAMCP | Claude Code |
| RhinoCommon / COMPAS, multi-file code, debugging | Claude Code |
| Judging viewport screenshots | Claude Code |
| Confidential letters, minutes, RFIs, fee text | Local: `qwen-local` |
| README drafts, docstrings, single small functions | Local: `qwen-local` |
| Confidential coding too hard for `qwen-local` | Optional: Qwen4 with Rhino closed (section 5) |

**Rule:** decide by confidentiality first, difficulty second. Anything sent to Claude Code leaves the laptop, including what LAMCP reads from the canvas and its screenshots.

## 2. Install the local model

Already done on this laptop. Keep these steps for a reinstall or a change of settings.

1. Install Ollama for Windows (`winget install Ollama.Ollama`). No Ollama account is needed; skip any sign-in prompt.
2. In PowerShell, run the lines below, then quit Ollama from the system tray and reopen it.

```powershell
setx OLLAMA_NO_CLOUD 1
setx OLLAMA_MAX_LOADED_MODELS 1
setx OLLAMA_FLASH_ATTENTION 1
setx OLLAMA_KV_CACHE_TYPE q8_0
```

3. Close and reopen PowerShell (and all of VS Code), then check that `ollama --version` prints a number.
4. Create the Modelfile. It is a text file that Ollama reads, not a set of PowerShell commands. This block writes it for you:

```powershell
mkdir "$HOME\ollama-setup" -Force
cd "$HOME\ollama-setup"
"FROM qwen3.5:9b", "PARAMETER num_ctx 16384" | Set-Content Modelfile -Encoding ascii
```

5. In the same folder:

```powershell
ollama pull qwen3.5:9b
ollama create qwen-local -f Modelfile
```

6. Check: `ollama list` shows `qwen-local`, and `ollama show qwen-local` lists `num_ctx 16384`.

Set the context explicitly: Ollama's default below 24 GB of VRAM is only 4K tokens, so long documents would be cut off.

**How the Modelfile works:** there is one for the whole laptop, in `C:\Users\<you>\ollama-setup`. Ollama reads it only when you run `ollama create`. Projects use the name `qwen-local`, never the file. After editing it, run the `ollama create` line again from that folder; nothing is downloaded again.

**If something fails:**

| Message | Fix |
|---|---|
| `The 'from' keyword is not supported` | The Modelfile text was pasted as a command. Use the block in step 4. |
| `Access to the path ...\Modelfile is denied` | `Modelfile` is probably a folder. Run `Rename-Item Modelfile Modelfile_old`, then repeat step 4. |
| `ollama is not recognized` | Close all PowerShell and VS Code windows and reopen them. If it still fails, Ollama isn't installed. |

## 2b. Alternative: the Hugging Face file with llama.cpp (test)

Use this **instead of** section 2 if `qwen-local` doesn't fit beside Rhino, or if 16K of context is too short. Don't run both at once.

It is the same Qwen3.5 9B model at the same 4-bit level. This version leaves out the image-reading part, so it is smaller (5.68 GB instead of 6.55 GB) and leaves room for a longer context. It cannot read images.

1. From the llama.cpp releases page, download the Windows CUDA build and its matching `cudart` zip. RTX 50 cards can use the CUDA 13.5 pair. Unzip both into `C:\llama`.
2. If Ollama is installed: `ollama stop qwen-local`
3. In `C:\llama` (the first start downloads the model from Hugging Face):

```powershell
.\llama-server.exe `
  -hf unsloth/Qwen3.5-9B-GGUF:Q4_K_M --no-mmproj `
  -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 `
  --port 8080
```

4. Open `http://localhost:8080` and paste your text there. The `ollama run` commands in section 4 don't apply to this method.
5. Check Task Manager with Rhino open: GPU 0 dedicated memory should stay under about 7.5 GB, and its shared memory near zero. If not, change `-c` to `16384`.
6. To stop it and free the GPU: press Ctrl+C in its terminal.

Avoid `ollama run hf.co/unsloth/Qwen3.5-9B-GGUF`. Unsloth warns that its Qwen3.5 files may not load in Ollama. Download only from publishers you recognise, such as `unsloth` or `Qwen`.

## 3. Share the GPU with Rhino (test)

Measured on 2 January 2027 while orbiting a Rhino viewport, before installing any model:

- RTX 5050 (GPU 0): 0.5 of 8.0 GB in use
- RAM: 21.1 of 31.3 GB in use

Estimated use by `qwen-local` at 16K context: about 6-7 GB. With the 0.5 GB above, that is 6.5-7.5 of 8 GB, so it should fit with little to spare. Do not raise `num_ctx` above 16384 unless the check below shows room.

1. Open a typical Rhino file. In PowerShell or the VS Code terminal, run these one at a time. Run the second within about 5 minutes, before the model unloads:

```powershell
ollama run qwen-local "Write a Python function that returns the centroid of a list of 3D points."
ollama ps
```

2. You want `100% GPU` and a context of `16384`. In Task Manager, memory should rise on GPU 0 (NVIDIA), not GPU 1 (Radeon).
3. If part of it runs on the CPU, or the viewport stutters:
   - First, lower `num_ctx` to `8192` in the Modelfile and run `ollama create` again.
   - Last resort: Windows Settings > System > Display > Graphics > Rhino > Power saving. This asks Windows to run Rhino on the Radeon, which uses more system RAM.
4. Before rendering or heavy modelling: `ollama stop qwen-local`

## 4. Use the local model from VS Code

**Optional: the official Ollama extension (test).** It adds `qwen-local` to the model picker in VS Code Chat. Install it only after the terminal commands below work.

- Publisher must be **Ollama** (ID `Ollama.ollama`). Needs VS Code 1.127 or newer. No sign-in for local models.
- Use Ask mode for questions and text. Agent mode needs more context than this laptop has room for.
- Before pasting confidential text, check that the picker shows `qwen-local`. The same picker can list cloud models.
- After the first message, run `ollama ps`: context should still be `16384` and the processor `100% GPU`.
- It does not provide autocomplete, and it does not replace Claude Code for LAMCP.

**Terminal method, no extension needed.** In the VS Code terminal (PowerShell), set UTF-8 once per session so German characters survive:

```powershell
$OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
```

Then:

```powershell
Get-Content .\minutes.md -Raw -Encoding UTF8 | ollama run qwen-local "Turn these notes into meeting minutes. Do not add facts."
```

To give it project background, send a short `context.md` along with the document:

```powershell
Get-Content .\context.md, .\minutes.md -Raw -Encoding UTF8 | ollama run qwen-local "Use the first text as background. Turn the second into meeting minutes. Do not add facts."
```

For a conversation, use `ollama run qwen-local` (type `/bye` to leave) or the Ollama app. Check every name, date and amount before sending anything.

**Where project information goes:**

| What | Where | Read by |
|---|---|---|
| Model and context length | `Modelfile`, one per laptop | Ollama, at `ollama create` |
| Project rules (units, naming, `# venv: mas-2627`) | `CLAUDE.md` in the project's main folder | Claude Code, automatically |
| Project background for the local model | `context.md` in the project folder | `qwen-local`, only when you send it |

Keep confidential details out of `CLAUDE.md`, and don't ask Claude Code to open a `context.md` that holds client information.

## 5. Optional: Qwen4 with Rhino closed (test)

Only for confidential work the 9B model can't handle. It needs llama.cpp, about 40 GB of free NVMe space and most of the laptop's RAM.

**Skip this for now.** Before starting Qwen4, Task Manager should show about 12 GB of RAM or less in use (estimate). It showed 21.1 GB on 2 January 2027. Only download it if closing Rhino, the browser and VS Code gets you that low.

1. From the llama.cpp releases page, download the Windows CUDA build and its matching `cudart` zip (3 December 2026 or later). Unzip both into `C:\llama`.
2. Close Rhino and run `ollama stop qwen-local`.
3. In `C:\llama`:

```powershell
.\llama-server.exe `
  -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL `
  --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU `
  --n-cpu-moe 36 --no-mmproj `
  -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 `
  --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 `
  --port 8080
```

4. Open `http://localhost:8080`.
5. If "Shared GPU memory" climbs in Task Manager, raise `--n-cpu-moe` by 1 or 2.

`36` is the source author's estimate, not a measured value.
Source: https://www.artificialignorance.net/run-qwen4-35b-a3b-8gb-12gb-16gb-gpu/

## 6. Claude Code and LAMCP

Install `uv` for Windows, not inside a conda environment, so Claude Code can always find it:

```powershell
winget install astral-sh.uv
```

Open a new terminal, check that `uvx --version` prints a number, then connect LAMCP:

```powershell
claude mcp add lamcp --scope user -- uvx lamcp
```

1. Put `Lamcp_Bridge.ghuser` in Grasshopper > File > Special Folders > Components Folder. Restart Rhino.
2. Place the LAMCP Bridge component and wire a True toggle to `enable`.
3. Turn off model training in Claude's privacy settings.
4. Keep command approval on. The bridge has no authentication or sandbox and can run any Python.
5. Work on a copy of the `.gh`. Set `enable` to False when finished.

To save usage:
- Ask for one script that does the whole sweep, not one call per slider value.
- Ask Claude to read connections and data as text before taking a screenshot.
- Start a new session for each definition.

**Python environments:** Ollama, LAMCP and Grasshopper don't use the conda environment shown in VS Code. Grasshopper picks its own through `# venv: mas-2627`. Only scripts run from VS Code need one; use a dedicated environment rather than `base`:

```powershell
conda create -n dfab python=3.9
conda activate dfab
pip install compas
```

Then choose `dfab` with **Python: Select Interpreter**. Packages installed there don't appear in Grasshopper.

## 7. Daily workflow

**First question for every task: is it confidential?** If yes, use `qwen-local`, or remove client names and site data before using Claude Code.

1. **Prepare:** commit `.py` files, copy the `.gh`, open Rhino and enable the LAMCP bridge.
2. **Plan (Claude Code):** inputs, outputs, units and how to check the result.
3. **Build (Claude Code + LAMCP):** one component or function at a time.
4. **Check (you):** runtime messages, item counts, tree paths, units, geometry.
5. **Commit** what works.
6. **Document (`qwen-local`):** letters, minutes and README drafts, from the VS Code terminal. Set UTF-8 first (section 4).
7. **Before rendering or heavy modelling:** `ollama stop qwen-local`.
8. **Close:** set the bridge's `enable` to False and run `ollama stop qwen-local`.

## 8. Not used on this laptop

- `mistral-small-4`: 119B model, far too large.
- `qwen3.8:27b`, `devstral-small-2:24b`: 15-18 GB files, would spill heavily out of 8 GB.
- Local models driving LAMCP while Rhino is open: not enough memory for the context an agent needs.
- Continue.dev: discontinued in June 2026.
- Ollama account and models with `cloud` in the name: not needed, and cloud models send text off the laptop.
- DeepSeek Harness (`dsh`): still a developer preview, and it doesn't solve the 8 GB limit. Reconsider with 24 GB or more of VRAM and a stable release.
- Autocomplete extensions: usually need a second model, which doesn't fit beside Rhino and Qwen.
