# Changelog

## 1.1.7 — unreleased

- Layer splits and transparent cut-outs are back, as prompts: Claude writes a prompt that names each
  layer (3 to 6), starting with the background, and keeps every element where it was. The
  instructions point to Google AI Studio, since the Gemini app doesn't offer layers. A worked
  example shows one.

## 1.1.6 — 2026-12-17

- The icon is back to exactly the file in the listing, unchanged since 1.0.2: the directory takes
  any change to an image in an update as a change to review. No change to the skill.

## 1.1.5 — 2026-12-17

- The changelog no longer names the icon file, so the directory's review doesn't take it for a file
  the plugin runs. No change to the skill.

## 1.1.4 — 2026-12-17

- Layer splits and transparent backgrounds come out of this edition: they work only through
  Google's paid service, which doesn't fit a plugin that needs no setup. The GitHub edition keeps
  them. Nano Banana 3 stays the default model.

## 1.1.3 — 2026-12-17

- The icon is a plain PNG: the embedded content-credentials (C2PA) data block is removed. The
  picture is unchanged. No change to the skill.

## 1.1.2 — 2026-12-16

- The icon moves back next to the plugin settings, where the directory's review asks for it, so it
  is kept apart from the skill files. No change to the skill.

## 1.1.1 — 2026-12-11

- The icon moves to the top folder of the plugin, where the directory looks for it, so the listing
  shows it instead of a placeholder. No change to the skill.

## 1.1.0 — 2026-12-11

Nano Banana 3, from the GitHub edition 1.2.0.

- Nano Banana 3 is the default Nano Banana model, with notes on 8K output.
- Also added layer splits and transparent backgrounds, taken out again in 1.1.4.

## 1.0.2 — 2026-12-11

For the directory review: no web addresses outside the README, changelog and licence.

- The skill and its reference notes name the Gemini app, AI Studio and the source guides without
  web addresses, and no longer list OpenAI's API endpoints.
- The privacy page points to the support link on the listing instead of a web address.

## 1.0.1 — 2026-12-03

Updated from the GitHub edition. Changed files:

- `skills/image-prompt-engineer/SKILL.md`

## 1.0.0 — first directory edition

The edition for Anthropic's plugin directory. It writes the same prompts as the GitHub edition
(1.0.0), from the same instructions and reference notes. What differs:

- No clipboard copy. Use the copy button on the prompt block.
- No image generation through an API: no scripts, no API keys. Asked to generate an image, Claude
  points you to the paste-ready prompt, and to the GitHub edition for the optional generation
  script.
- No API request examples in the Nano Banana notes.
- Markdown only: no scripts, hooks, servers or install steps.
