---
name: pr-visual-previews
description: Use when preparing, creating, or updating any pull request in this repository. Capture matching desktop and mobile browser screenshots for every changed UI state and embed the before-and-after pairs in the PR description.
---

# PR visual previews

Every PR, including a draft, needs a **Visual previews** section in its
description. A reviewer should see each change directly in the rendered body.

## Plan the comparisons

1. Review the diff against the PR target. List the affected routes, components,
   and states, including changes introduced through shared CSS or JavaScript.
2. Show each change at a readable scale. One screenshot can cover several
   changes when all are clearly visible. Add a focused view for small details
   or changes below the fold.
3. Reproduce the interaction. For example, open a changed context menu on
   the same item, or scroll until a floating call button and cookie notice
   are both visible. Capture each affected state, such as a dialog open,
   a form error, or a dismissed banner.
4. For additions or removals, show the same location before and after. For a
   mobile-only change, include the corresponding desktop view to show parity,
   and vice versa. For a PR with no visible change, show the relevant screen
   unchanged on both devices. Use the homepage for repository-only changes.

## Capture both revisions

- **Before** is the merge base of the PR target and the branch. **After** is
  the proposed head. Serve both revisions separately using a clean worktree
  for the baseline. This static site runs with `python3 -m http.server` from
  each checkout on different local ports.
- Use a desktop browser at **1440 × 900** and a mobile browser at **390 × 844**
  by default. Playwright Chromium with a mobile device profile and touch
  enabled is suitable for mobile. Add other sizes when a breakpoint matters.
- Match the route, viewport, scroll position, data, and interaction in each
  pair. Start with equivalent storage and cookie choices. Wait for fonts,
  images, and transitions to settle. Use sample data and inspect the captures
  for private information.

## Embed and verify

Upload screenshots to GitHub or use reviewer-accessible, commit-pinned image
URLs. If storing captures in this repo, use `tests/screenshots/<feature>/`,
which GitHub Pages excludes. Use Markdown images so all four previews render
inline. Links alone, comments, collapsed sections, and CI artifacts are
insufficient.

Repeat this block for each view or state. Replace the example title, sizes,
alt text, and all four URL placeholders with the actual comparison.

```markdown
## Visual previews

### Contact page — context menu open

| Browser | Before | After |
| --- | --- | --- |
| Desktop · 1440 × 900 | ![Desktop menu before](DESKTOP_BEFORE_URL) | ![Desktop menu after](DESKTOP_AFTER_URL) |
| Mobile · 390 × 844 | ![Mobile menu before](MOBILE_BEFORE_URL) | ![Mobile menu after](MOBILE_AFTER_URL) |
```

Before opening the PR, check each image against the diff. If a capture or
upload fails, resolve it or report the blocker before creating the PR.
After creating or updating the PR, verify that GitHub renders every image in
the description. Refresh affected comparisons when the branch changes.
