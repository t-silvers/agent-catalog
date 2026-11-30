---
applyTo: "**/*.ipynb"
---

# Notebook Reproducibility Discipline

- Keep notebooks deterministic from top to bottom with fixed random seeds and no hidden out-of-order cell state.
- Prevent data leakage: fit preprocessors, scalers, encoders, and thresholds strictly inside training folds rather than across full datasets.
- Move reusable transformations and evaluation logic into tested `.py` modules instead of duplicating code across cells.
- Clear or scrub secrets, host paths, and noisy transient outputs before committing.
