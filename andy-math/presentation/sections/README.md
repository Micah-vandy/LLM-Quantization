# Team sections

The root `slides.md` currently contains the group introduction and Person 1's
mathematical accuracy section. Persons 2–4 can add their sections after the
conclusion.

| Person | Experiment | Suggested section label | Status |
|---|---|---|---|
| 1 | Mathematical accuracy | `RESULTS` / `DISCUSSION` | Complete; provisional grading |
| 2 | Code generation accuracy | `CODE GENERATION` | Not supplied |
| 3 | Inference speed and latency | `INFERENCE SPEED` | Not supplied |
| 4 | Memory and storage | `MEMORY & STORAGE` | Not supplied |

## Workflow

1. Copy the block from `_template.md` into `slides.md` after the conclusion
   slide.
2. Set `section`, `title`, and `subtitle` in the frontmatter.
3. Add figures to `public/figures/` and reference them as `figures/name.svg`.
4. Add the source note and references.
5. Run `pnpm verify` and `pnpm qa`.
6. Do not invent results. Use clearly marked placeholders if data are pending.

The layout footer and page numbers are automatic. Keep the same typography and
palette.
