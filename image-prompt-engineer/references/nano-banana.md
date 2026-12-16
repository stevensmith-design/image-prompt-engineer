# Nano Banana (Google Gemini Image)

Last checked against Google's Gemini API docs on 11 December 2026. Models change often: check
<!-- github-only:start replace=nano-banana-docs -->
https://ai.google.dev/gemini-api/docs/image-generation before relying on the limits below.
<!-- github-only:end -->

## Models

| Model | ID | Use it when |
|---|---|---|
| **Nano Banana 3** (default) | `gemini-nano-banana-3` | Almost everything. Google's recommended model for new work, and the only one with 8K, transparent backgrounds and layers. |
| Nano Banana 2.1 | `gemini-nano-banana-2.1` | The previous default. Use it when the user asks for it. |
| Nano Banana Pro | `gemini-3-pro-image` | Style reference images (the only model with a style role), professional typography, or the user asks for Pro. |
| Nano Banana 2 | `gemini-3.1-flash-image` | The user needs 0.5K (512px) output. Previous generation. |
| Nano Banana 2 Lite | `gemini-3.1-flash-lite-image` | Cheap, fast 1K drafts with no search grounding. |

`gemini-2.5-flash-image` (the original Nano Banana) is legacy. Don't recommend it for new work.

## Limits

| | 3 | 2.1 | Pro | 2 | 2 Lite |
|---|---|---|---|---|---|
| Resolutions | 1K, 2K, 4K, 8K | 1K, 2K, 4K | 1K, 2K, 4K | 0.5K, 1K, 2K, 4K | 1K only |
| Reference images (max 14 total) | 10 objects + 4 characters | 10 objects + 4 characters | 6 objects + 5 characters + 3 style | 10 objects + 4 characters | 14 objects |
| Search grounding | Web + image search | Web + image search | Web search | Web + image search | No |
| Thinking levels | minimal, medium, high (default medium) | minimal, medium, high (default medium) | Always on | minimal, high (default minimal) | minimal, high |
<!-- github-only:start replace=nano-banana-layers-row -->
| Transparent backgrounds and layers | Yes, through the API | No | No | No | No |
<!-- github-only:end -->

**Aspect ratios:** `1:1`, `2:3`, `3:2`, `3:4`, `4:3`, `4:5`, `5:4`, `9:16`, `16:9`, `21:9`. Nano
Banana 3, 2.1 and 2 also support the extreme ratios `1:4`, `4:1`, `1:8`, `8:1`.

**Resolution values** are case-sensitive in the API: `"2K"`, not `"2k"`. Default is 1K.

All outputs carry a SynthID watermark.

## Defaults

- Model: `gemini-nano-banana-3`
- Aspect ratio: `16:9`
- Resolution: `1K` for drafts. Suggest `2K` or `4K` for final assets, and `2K` or more for dense text.
  Suggest `8K` only when the user needs a very large file: it costs about ten times as much as 1K
  and can take several minutes.

## Where to paste

You usually won't know where the user pastes, so the prompt must work in all of these. The brief
always carries the aspect ratio, and settings are a bonus where the tool has them.

<!-- github-only:start replace=nano-banana-gemini-app -->
- **Gemini app** (gemini.google.com or the mobile app): paste the prompt and send. The app has no
<!-- github-only:end -->
  aspect ratio or resolution setting and may choose the model itself, so the brief must end with the
  aspect ratio ("Wide 16:9 landscape format."). Don't promise a specific model or resolution here.
  For text-heavy images, tell the user that results may vary with the model the app uses. This is
  the free option and the default to recommend.
<!-- github-only:start replace=nano-banana-ai-studio -->
- **Google AI Studio** (aistudio.google.com): pick the model, aspect ratio and resolution in the
<!-- github-only:end -->
  settings panel, then paste the prompt. Best for control, but image generation needs a paid API
  key with billing enabled (the free tier has no image quota). Mention it only as the option for
<!-- github-only:start replace=nano-banana-api -->
  users who already have one, or when the user asks for something only the API does: layers or a
  true transparent background (see below).
- **API / Vertex AI**: send the prompt as `input`, and set `aspect_ratio`, `image_size` and (Nano
  Banana 3) `background` in `response_format`.
<!-- github-only:end -->
  <!-- github-only:start -->
  See `scripts/generate.py`.
  <!-- github-only:end -->

## Prompting rules for Nano Banana

- **Write a narrative description, not a keyword list.** Google's own examples are full,
  descriptive sentences. The more specific the scene, the more control you get.
- **Text rendering is a strength.** State the exact text in quotes, a descriptive font style, and
  the colour scheme. Use 2K or more for dense text. Pro is an alternative for professional
  typography.
- **Leave room for overlaid text** by placing the subject off-centre and describing the empty
  background ("subject in the lower-right third, wide empty sky above").
- **References:** stay within the per-model limits above. For characters, say "keep the exact face,
  hair and clothing from Image 1". Use Pro when the user wants dedicated style references.
- **Sequential art and storyboards:** Google names Pro and Nano Banana 2 as the strongest. Offer
  Pro when one character has to stay consistent across many frames.
- **Editing:** attach the image and say what should change and what should stay the same. The model
  matches the original's style, lighting and perspective. For several rounds of edits, continue the
  same conversation (or pass `previous_interaction_id` in the API) instead of starting over.
- **Search grounding:** for real-time data (weather, scores, stock charts, recent events), tell the
  model to search, then say how the result should change the image. In the API, add
  `tools: [{"type": "google_search"}]`. Not available on 2 Lite.
- **Localization:** Nano Banana can translate text in place. Ask for "the same design with the text
  translated into Japanese", and check the output with a native speaker before using it.

## Layers and transparent backgrounds (Nano Banana 3)

<!-- github-only:start replace=nano-banana-layers-intro -->
Both are Nano Banana 3 features that Google documents for the Gemini API (`v1beta`) only, not for
the Gemini app. Point the user to the API (AI Studio or Vertex AI, with a paid API key), and don't
promise a real transparent file or separate layers from the Gemini app.
<!-- github-only:end -->

**Transparent background:** in the prompt, say "isolated on a transparent background". Don't write
"checkerboard", "white background", "black background" or "solid background": the model draws
them. For glass, smoke or hair, describe the soft edge ("semi-transparent in the alpha channel").
<!-- github-only:start -->
In the API, set `background` to `transparent` (PNG output; JPEG is refused).
<!-- github-only:end -->

**Layers:** Nano Banana 3 splits an existing image into 3 to 6 full-canvas PNG layers in one
request. Layer 0 is the background, with the foreground removed and the gaps filled in. Each other
layer is one element on a transparent canvas, at its original position and size, so the layers
stack back into the original. It works on an attached image: for a new image, write the image
prompt first, then the layer prompt for the result.

- Name every layer, in order, starting with "Layer 0: the background". Don't just ask to "split
  into layers".
- Group small items into one layer so the total stays between 3 and 6.
- Say every element stays at its exact original position and size, and that nothing is
  re-centred, enlarged or cropped.
- Match the source image's aspect ratio.
<!-- github-only:start -->
- In the API, use PNG output and leave `background` on `auto`.
<!-- github-only:end -->
- Layer 0 is redrawn across the whole frame, so its pixels can shift slightly. Layers are pixels:
  text in a layer isn't editable, so suggest setting text the user will change in their design
  tool instead.
<!-- github-only:start replace=nano-banana-slow -->
- Google's examples use thinking `medium` or `high`. Expect a slow response, up to several minutes.
<!-- github-only:end -->

Pattern: "Decompose Image 1 into 4 separate full-canvas registered layers. Layer 0: the background,
with [elements] removed and the gaps filled in. Layer 1: [element]. Layer 2: ... Each element is
isolated at its exact original position and size on a transparent background. Don't re-center,
enlarge or crop any element."

<!-- github-only:start -->
**Editable SVG:** the API can also return a layered SVG with live, editable text, as a task setting
rather than a prompt. Mention it only to users on the API who need editable vector text.

## API notes

The Gemini API generates images through the Interactions endpoint:

```
POST https://generativelanguage.googleapis.com/v1beta/interactions
x-goog-api-key: $GEMINI_API_KEY

{
  "model": "gemini-nano-banana-3",
  "input": [
    {"type": "text", "text": "<prompt>"},
    {"type": "image", "mime_type": "image/png", "data": "<base64>"}
  ],
  "response_format": {"type": "image", "mime_type": "image/jpeg", "aspect_ratio": "16:9", "image_size": "2K"}
}
```

Up to two interim "thought" images may come back before the final one. The last image is the
final render. For Nano Banana 3, `background` (`auto`, `opaque` or `transparent`) also goes in
`response_format`; `transparent` needs `"mime_type": "image/png"`. A layer request returns one PNG
per layer.
<!-- github-only:end -->
