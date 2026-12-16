# Changelog

## Unreleased

- README: Install now offers the plugin from Anthropic's plugin directory, alongside the GitHub edition.
- `plugin/`: layers, transparent backgrounds and the editable SVG note are GitHub-only, so the directory edition no longer points to the paid Gemini API.
- `plugin/`: the icon is the live listing's file again, byte for byte (the directory refuses a changed image in an update); `--check` fails if it differs, replacing the metadata check.
- `plugin/`: its changelog no longer names the icon file, which the directory refused as a reference to a file the plugin runs; `--check` fails on plugin text that names a bundled image.
- `plugin/`: layer and transparent-background prompting is back in the directory edition; only the API settings, the paid key and the SVG note stay GitHub-only.
- `plugin/`: the icon no longer carries its embedded C2PA data block; `--check` fails on a PNG with any metadata.
- `plugin/`: the icon goes back to `plugin/.claude-plugin/icon.png`, the only place the directory reads it (its review refused the icon at the plugin root). `--check` fails on an icon anywhere else, or on any other image.

## 1.2.0 — 2026-12-11

- Nano Banana 3 (`gemini-nano-banana-3`) is the new default Nano Banana model, with 8K output, transparent backgrounds and layers. Its reference notes cover both, and say they need the Gemini API, not the Gemini app.
- Layer splits: the skill writes a prompt that splits an existing image into 3 to 6 layers (new `decompose` operation and `layers` field, Example 10, eval 14). The skill's description mentions layers and cut-outs, so it triggers for them.
- `scripts/generate.py`: Nano Banana 3 by default, `background` for Nano Banana 3, `--layers` saves every layer, 8K, and a longer timeout.
- `tools/sync_plugin.py --check` also runs the directory's word check (web addresses, domains, download and install wording, variables, CLI options) on `plugin/`; web addresses in the skill are marked GitHub-only.

## 1.1.0 — 2026-12-03

- `plugin/`: a directory edition for Anthropic's plugin directory, generated from `image-prompt-engineer/`: the same prompts, without the clipboard and API-generation extras.
- `tools/sync_plugin.py` generates and checks `plugin/`, with GitHub-only text marked in the skill; a git hook (`tools/setup.sh`), a GitHub Action and `tools/release_directory.sh` keep it in sync.
- README: links to stevensmith.dev carry `utm_source=github` and the repo name, so visits from the repo can be counted.
- README: a "Made by" line linking to stevensmith.dev, and one example image under it.

## 1.0.0 — 2026-10-26

First public release.

- Writes image prompts for Nano Banana (Gemini Image) and GPT Image (OpenAI / ChatGPT).
- One prompt to paste: a short plain-language brief on top (scene, mood, how elements relate, the
  rules that must not fail, the aspect ratio), with the JSON details underneath.
- Prompt first, questions after: you get a finished prompt in the first reply, with sensible
  defaults and a few optional tweaks.
- Works by copy and paste in the free Gemini app or ChatGPT. No API key or setup.
- Each prompt comes with four short instructions: where to paste it (new chat or the same one),
  the target size, what to attach, then the prompt.
- Five frameworks: text-to-image, multimodal, web-search, text rendering and creative director.
- Model IDs, sizes, limits and prompting rules for each model in `references/`, each with a
  "last checked" date.
- Nine worked examples, including a complex multi-character, bilingual scene, and a complete
  answer as the user sees it.
- In Claude Code: answers stay in the chat, and the prompt goes to your clipboard when you say
  "copy".
- Optional `scripts/generate.py` (Python standard library only) to generate and edit images through
  the Gemini or OpenAI API, with a dry-run mode and a record of the prompt saved next to each image.
- Example images in the README, made with Nano Banana from prompts this skill wrote.
- Thirteen evals.
