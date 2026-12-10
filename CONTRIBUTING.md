# Working together

Use short-lived branches and pull requests so teammates can review changes.

```bash
git switch main
git pull --ff-only
git switch -c experiment/speed
# Edit your files, then inspect what will be committed.
git status
git add experiments/speed
git commit -m "Add speed experiment implementation"
git push -u origin experiment/speed
```

Open a pull request to `main`. Other suggested branches are `experiment/math`, `experiment/coding`, and `experiment/memory`. Stage additional files explicitly when needed. After merging, start new work from updated `main`.

Coordinate changes to shared configuration and prompts. Record completed work in CONTRIBUTIONS.md, include run instructions with scripts, and preserve raw measurements behind every graph. Do not commit credentials, downloaded model weights, private data, or fabricated results.
