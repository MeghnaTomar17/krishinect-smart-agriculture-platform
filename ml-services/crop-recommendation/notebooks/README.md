# Notebook conventions

Notebooks are for experimentation and analysis, including dataset research, EDA, model comparisons, visualization, and hypothesis testing. They are not the sole source of production logic; reusable code should move into `src/` and receive automated tests.

Use sequential, descriptive names. Planned notebooks, which are not created yet, are:

```text
01_dataset_research.ipynb
02_eda.ipynb
03_preprocessing.ipynb
04_baseline_models.ipynb
05_advanced_models.ipynb
06_hyperparameter_tuning.ipynb
07_evaluation.ipynb
08_explainability.ipynb
```

Avoid machine-specific absolute paths. Record relevant assumptions, dataset source and version, random seed, and results so experiments are reproducible as far as reasonably possible.
