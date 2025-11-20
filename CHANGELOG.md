## v0.2.0  structured digests and cleaner Telegram output

## Tito Autoposter: Structured digests, smarter dedupe and cleaner Telegram output

### Highlights
- Switched digest generation to a structured JSON format (title, intro, stories, outro, links) and now assemble the final Telegram text on the Python side. This guarantees stable formatting with an intro block, a bullet list of stories and a clearly separated summary section.
- Stronger URL based deduplication and link normalization, including proper handling of feeds that only expose `guid`.
- Cleaner Telegram HTML output, with inline anchors only, no naked URLs in the body and no “Sources” block at the bottom.

### LLM and digest logic
- Introduced a structured `post` format in the LLM response:
  - `title` one short informative headline
  - `intro` a list of one or two short sentences explaining why this digest matters
  - `stories` a list of three or four key stories, each one or two sentences with concrete facts and consequences
  - `outro` one or two sentences of real analysis, not generic “this is important for the market”
  - `links` an array of `{url, anchor}` pairs for the most important stories
- Added `assemble_post_body(intro, stories, outro)` that builds the final Telegram body:
  - intro as a single paragraph
  - each story on its own line prefixed with `•`
  - a blank line before the final summary
  - a fixed marker line `По итогу,` and then the summary text
- The first letter of the summary paragraph is forced to lowercase after `По итогу,` for a more natural reading flow.
- The system prompt was updated so the model:
  - works with the structured format instead of free form text
  - avoids repeating stories already covered in `previous_digests` unless there are genuinely new facts
  - provides anchors that exactly match phrases in the text, so HTML link injection is reliable.

### URL handling, dedupe and DB changes
- Added robust URL normalization:
  - strip typical tracking parameters
  - normalize scheme and host
  - treat `guid` as `link` when RSS items omit the `link` field but provide a URL shaped `guid`.
- Added `canonical_link` support and a unique index on it so the same news item from different feeds is stored only once.
- Items without any usable link are dropped early in `normalize_entry`.
- In memory title based deduplication inside a single digest run ensures we do not send near identical stories multiple times to the LLM.

### Filtering and payload window
- Switched to a “wide net” approach:
  - removed the strict `GOOD_KEYWORDS` positive filter so more potentially relevant items reach the LLM
  - expanded the negative filter list for obvious trash, clickbait and boilerplate press releases
- Increased the time window per run and the number of items passed to the model so each 12 hour digest sees more of the market context.

### Telegram formatting and links
- Introduced `_clean_body_text` which:
  - removes raw URLs and `(https://...)` tails from the generated body
  - keeps newlines intact
  - ensures each `•` bullet starts from a new line, even if the model tried to put everything into one sentence.
- `build_telegram_message_html` now:
  - escapes all HTML properly
  - injects inline `<a href="...">anchor</a>` links only when the anchor phrase actually exists in the body
  - completely drops any fallbacks with naked URLs or a “Sources” section at the bottom.

### Dash and hyphen normalization
- Added `normalize_dashes` which converts all long and medium Unicode dashes into a simple ASCII hyphen.
- Added `normalize_hyphens_with_spaces` which enforces `word - word` spacing for hyphens:
  - `OG-холдеров` becomes `OG - холдеров`
  - `Layer-2` becomes `Layer - 2`
  - existing spaced forms like `OG - холдеров` are left untouched.
- Both title and body are passed through these normalizers so the final output is stylistically consistent and does not leak “AI looking” dashes.

### Debug and observability
- Added more debug prints across the pipeline:
  - RSS fetch and filtering stats
  - LLM payload meta and items count
  - raw LLM JSON response preview
  - final assembled body and links before sending to Telegram
  - DB writes for digests
- This makes it easier to inspect what exactly went into the digest and how the model interpreted the input.

### Scheduling and window
- Digest is now designed to be run twice per day:
  - around 08:00 and 20:00 Moscow time
  - with a 12 hour lookback window and larger item limits per run
- This keeps the channel fresh, while giving the model enough context to pick only the few stories that actually matter.
