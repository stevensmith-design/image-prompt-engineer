# Image Prompt Engineer

**High-quality AI images, without learning how to write prompts.**

Great AI images come from detailed prompts: the subject, the framing, the light, the lens, the
materials, the exact text, who stands where. Most people don't have the time or the know-how to
write all that, so they type a short sentence and get a generic result.

This plugin writes the detailed prompt for you. Tell Claude what you want in plain words and it
gives you one finished prompt straight away, written the way the image model reads best: a
plain-language brief on top, with structured JSON details underneath. It fills in the details you
didn't mention with sensible choices, tells you what it chose, and offers a couple of optional
tweaks. It's tuned for Google's Nano Banana (Gemini Image) and OpenAI's GPT Image. No API key, no
setup, no prompt engineering.

![Cinematic photo of a ramen stall in a rainy Tokyo alley at night: an elderly chef ladling broth, two customers at the counter, red lanterns reading ラーメン, a Japanese menu board](https://raw.githubusercontent.com/stevensmith-design/image-prompt-engineer/main/docs/images/ramen-stall-json-only.jpeg)

<sub>Made with Nano Banana in the Gemini app, from a prompt this skill wrote.</sub>

## How to use it

1. **Ask Claude for an image in plain words.** For example: "Write me a Nano Banana prompt for a
   cosy hero image for my bakery's website", or "I need a ChatGPT image prompt for a logo sticker".
   The skill starts on its own.
2. **Copy the prompt.** Claude answers in the chat with a short heading, four lines telling you
   where to paste it, the target size and what to attach, then the prompt in one block. Use the
   copy button on the block.
3. **Paste it into your image app:** the [Gemini app](https://gemini.google.com) for Nano Banana,
   or [ChatGPT](https://chatgpt.com) for GPT Image. Want changes? Tell Claude ("warmer light",
   "add the shop name on the sign") and it rewrites the prompt.

## What it runs and sends

- The plugin is Markdown instructions only: one skill and its reference notes.
- It runs no code, makes no network calls, and has no hooks, servers or connectors.
- It writes no files, unless you ask Claude to save a prompt.
- It keeps nothing between conversations.
- You paste the prompt into Gemini or ChatGPT yourself.

The [GitHub edition](https://github.com/stevensmith-design/image-prompt-engineer) of the same skill
adds optional extras for Claude Code: putting the prompt on your clipboard, and a script that
generates the image through the Gemini or OpenAI API with your own key. See its
[README](https://github.com/stevensmith-design/image-prompt-engineer#install) for how to install it.

Privacy: [PRIVACY.md](PRIVACY.md).

## Credits

The five frameworks and base formulas build on Google Cloud's
[Ultimate prompting guide for Nano Banana](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-nano-banana)
and OpenAI's [image prompting guide](https://developers.openai.com/api/docs/guides/image-prompting).

Not affiliated with Google, OpenAI or Anthropic. Nano Banana, Gemini, GPT Image and ChatGPT are
trademarks of their owners.

## License

[MIT](LICENSE.md) © 2026 Steven Smith

Made by [Steven Smith](https://stevensmith.dev?utm_source=claude-directory&utm_campaign=image-prompt-engineer).
