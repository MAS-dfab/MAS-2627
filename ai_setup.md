Computational Design AI Ecosystem — Reference Architecture

Target Stack: Rhino / Grasshopper (GH LAMCP), GhPython / RhinoCommon, VS Code, Studio Admin
Strategy: Hybrid Local + Cloud Split (~70% Local Open-Weight / ~30% Cloud Frontier)
Compliance & Privacy: Local-first execution for confidential client data, fee proposals, and proprietary studio definitions (GDPR-safe, zero third-party cloud leakage).

1. Architectural Verdict: Is This Setup Recommended?


✅ What Is Strongly Recommended

• Splitting high-frequency MCP loops from frontier reasoning: GH LAMCP workflows trigger dozens of rapid JSON tool calls (placing nodes, adjusting sliders, wiring data trees). Offloading these repetitive loops to local open-weight models prevents burning through your Claude Pro rate limits mid-sprint.
• Keeping client & project data strictly local: Running Mistral Small 4 locally for .md documentation, meeting minutes, and RFIs ensures client names, budgets, and building data never leave your workstation.
• Retaining a single ~$20/mo Claude Pro subscription: Frontier multimodal vision and multi-file refactoring remain noticeably stronger in Claude than in mid-sized local models—especially when debugging 3D viewport screenshots or tangled Grasshopper canvases.

⚠️ What You Should Do Differently (Critical Adjustments)

1. Do NOT load multiple large models into VRAM simultaneously while Rhino is open: Rhino 8 / Grasshopper viewports consume significant GPU memory. Keep only one active model loaded in Ollama at a time (OLLAMA_MAX_LOADED_MODELS=1), or offload layers to system RAM if VRAM gets tight.
2. Avoid running vision/screenshot analysis locally: Mid-sized local vision models struggle with spatial 3D geometry critique and dense Grasshopper wire topologies. Keep 85%+ of screen capture tasks on Claude Code.
3. Standardize on one local agent harness in VS Code: Instead of juggling too many extensions, pair Claude Code (cloud escalation) with either Cline (for local GH LAMCP + file agent loops) or Continue.dev (for instant inline GhPython autocomplete), or route Claude Code directly to Ollama when rate-limited.
4. Enforce context window discipline locally: Local models degrade in speed and accuracy past 16k–32k tokens. Keep local prompts modular (single script or sub-cluster) rather than dumping entire repositories into local context.

2. Model Roster & Hardware Allocation


Local Open-Weight Models (Zero Cost / No Registration Required)

All models below use permissive Apache 2.0 licenses (safe for commercial architectural practice).

Role	Primary Model	Fallback / Lighter Option	Quantization	Target Hardware
Coding & GH LAMCP Agent
	qwen4:35b-a3b (or qwen3.8:27b)	devstral-small-2:24b (or qwen3:8b for 16GB)	Q4_K_M	24 GB VRAM or 32–48 GB Mac Unified RAM
Markdown, Specs & Admin
	mistral-small-4:24b	ministral-3:14b	Q4_K_M	24 GB VRAM or 32–48 GB Mac Unified RAM

Local Open-Weight Models (Zero Cost / No Registration Required)Export to Sheets

Cloud Subscription (Escalation Tier)

• Plan: Claude Pro (~€21.60/mo incl. VAT in EU / ~$20/mo US)
• Interface: Claude Code (VS Code extension & CLI)

3. Workload Redistribution Matrix


Workflow Task	Local (Qwen / Mistral)	Cloud (Claude Code)	Operational Rule
GH LAMCP Canvas Loops
	75%	25%	Use Claude to architect the initial graph topology; switch to local Qwen4-35B-A3B / Devstral Small 2 for iterative node wiring, slider tweaks, and parameter sweeps.
Python (GhPython / RhinoCommon)
	65%	35%	Use local models for inline autocomplete, list/data-tree utilities, and boilerplate. Escalate complex Brep/Mesh math and custom solvers to Claude.
Screen Captures (Viewport / Canvas)
	15%	85%	Keep visual 3D critiques, geometry collision checks, and canvas wire inspections on Claude Code. Use local only for basic error popup OCR.
Markdown (.md) & Practice Admin
	85%	15%	Default to local Mistral Small 4 for READMEs, docstrings, dev logs, RFIs, and EN/DE client correspondence.

3. Workload Redistribution MatrixExport to Sheets

4. Installation & Setup Checklist


Step 1: Install Local Runtime (Ollama)

1. Download and install Ollama for your OS (no account required).
2. Set environment variables to protect your 3D viewport VRAM:
	• OLLAMA_MAX_LOADED_MODELS=1 (prevents two models from colliding in VRAM)
	• OLLAMA_FLASH_ATTENTION=1 (reduces memory overhead on longer contexts)
3. Pull your local models via terminal:bash
ollama pull qwen4:35b-a3b
ollama pull mistral-small-4:24b
# Optional dedicated coding alternative:
ollama pull devstral-small-2:24b
Use code with caution.

Step 2: Configure VS Code Hybrid Stack

1. Cloud Agent: Keep Claude Code logged into your Claude Pro account for heavy reasoning and screenshot analysis.
2. Local Agent & Autocomplete:
	• Install Cline (or Continue.dev) in VS Code.
	• Set API Provider to Ollama (http://localhost:11434).
	• Map qwen4:35b-a3b as your active coding/MCP model and mistral-small-4:24b for documentation/writing tasks.
	• Connect your GH LAMCP server config to Cline so local models can execute Grasshopper canvas tool calls directly.

Step 3: Optional Local Document RAG (Studio Admin)

• Install AnythingLLM or Open WebUI pointed at your local Ollama instance if you want searchable Q&A over local building codes, fee schedules, and project PDFs without cloud uploads.

5. Daily Operating Protocol (SOP)

1. Start Local: Open Rhino/Grasshopper + VS Code. Default to your local agent (Qwen / Mistral) for scripting, .md logs, and iterative GH LAMCP adjustments.
2. Escalate Intentionally: Switch to Claude Code only when:
	• Uploading a viewport or Grasshopper canvas screenshot.
	• Refactoring across 3+ interconnected files.
	• Debugging a persistent RhinoCommon geometry kernel error.
3. Purge Context Between Tasks: Start fresh chat sessions when switching between Grasshopper definitions or admin documents to keep local token generation fast and VRAM usage predictable.