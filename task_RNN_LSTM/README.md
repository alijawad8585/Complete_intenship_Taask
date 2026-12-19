# Understanding RNN Limitations and How LSTM Solves Them

A practical learning lab with executable Jupyter notebooks, explanatory Markdown, local figures, and reproducible results.

## Start here

Open [Module 1: Sequence Fundamentals](notebooks/01_Sequence_Fundamentals.ipynb).

**Current scope:** Module 1 is implemented and executed. The supplied outline explicitly asks to finish Module 1 and its assessment before starting Module 2. Training, BPTT, gradient experiments, LSTM, and IMDb are later modules, not completed experiments in this version.

The notebook assumes beginner level. It uses simple English with Roman Urdu intuition notes and follows **Understand → Predict → Build → Observe → Experiment → Explain → Recall**.

## Run locally

From this `RNN` folder in PowerShell:

```powershell
python -m pip install -r requirements.txt
python -m jupyterlab notebooks/01_Sequence_Fundamentals.ipynb
```

Or open the notebook in VS Code, select a Python kernel with the requirements installed, and choose **Run All**. Saved outputs are already included. The notebook finds `RNN` when launched from the notebook folder or a parent folder. For other launch locations, set `PROJECT_ROOT_OVERRIDE` in its setup cell.

For Google Colab, upload the notebook. If an import is missing, run `%pip install numpy pandas matplotlib ipywidgets` in a new cell, then restart the runtime and run all cells. With no existing project folder, the notebook creates `RNN` under the runtime's working directory. Download any results you want to keep before the Colab runtime ends.

## What Module 1 contains

- Word tokenization, token IDs, sequence length, case/punctuation handling, and unknown words.
- One-hot input vectors: token IDs are categories, not numeric magnitudes.
- A comparison with an order-insensitive bag-of-words baseline, including why this does not describe every feedforward model.
- Manual NumPy implementations of `h_t = tanh(W_xh x_t + W_hh h_(t-1) + b_h)` and `y_t = W_hy h_t + b_y`.
- Shapes, weights, a numerical trace for every word, and a worked first time step.
- An unrolled architecture with inputs, hidden states, recurrent arrows, and outputs.
- Word-order and recurrence-ablation experiments with controlled vocabulary and weights.
- An optional interactive time-step explorer with a static explanation available in every notebook viewer.
- Practical tasks, a quiz, answer key, and a Module 2 readiness checklist.

The weights are **untrained**, and outputs are raw numeric channels with no sentiment labels or probabilities. State differences demonstrate computation and context dependence; they do not establish language understanding, memory quality, or a vanishing-gradient failure.

## Roadmap from the supplied outline

| Notebook | Topic | Status |
| --- | --- | --- |
| `01_Sequence_Fundamentals.ipynb` | Sequence data and manual RNN forward pass | Implemented and executed |
| `02_RNN_From_Scratch.ipynb` | Next-number prediction, BPTT, and PyTorch comparison | Planned |
| `03_RNN_Hidden_State_Visualization.ipynb` | Hidden-state heatmaps and sequence length | Planned |
| `04_RNN_Limitations.ipynb` | Controlled delayed-memory task | Planned |
| `05_Vanishing_Exploding_Gradients.ipynb` | Gradients through time and clipping | Planned |
| `06_LSTM_Gates_Visualization.ipynb` | Interactive gates and cell-state updates | Planned |
| `07_LSTM_From_Scratch.ipynb` | Manual NumPy LSTM cell | Planned |
| `08_PyTorch_LSTM.ipynb` | PyTorch LSTM and tensor shapes | Planned |
| `09_IMDB_RNN_Model.ipynb` | IMDb preprocessing and RNN training | Planned |
| `10_IMDB_LSTM_Model.ipynb` | Matched-split LSTM training | Planned |
| `11_RNN_vs_LSTM_Comparison.ipynb` | Measured comparison dashboard | Planned |

Planned notebooks are not empty placeholder files. No IMDb download or PyTorch installation is needed for Module 1.

## Files and outputs

```text
RNN/
├── notebooks/01_Sequence_Fundamentals.ipynb
├── datasets/module01_sentences.json
├── models/module01_untrained_weights.npz
├── visualizations/hidden_states/       # architecture, hidden states, experiments
├── visualizations/comparison/          # activation function plot
├── results/                           # vocabulary, traces, checks, environment
├── requirements.txt
├── README.md
└── tools/build_module1.py              # notebook construction source
```

All instructional code is present in the notebook itself; it does not import `tools/build_module1.py`. The construction script is for maintaining the lesson. Rebuilding replaces the notebook's saved outputs, so use it only when deliberately regenerating the lesson.

Run all cells in order after changing the setup or model. Generated files with the same names are replaced inside this project.

## Verification

The delivered notebook is validated with `nbformat` and executed in a fresh kernel. Its final code cell checks tokenization, one-hot inputs, forward-pass dimensions, bounded hidden states, unknown and empty inputs, same-prefix consistency, and a controlled removal of the recurrent connection. The exact environment and check outcomes are saved in `results/module01_environment.json` and `results/module01_checks.json`.

## References

- [NumPy: elementwise tanh](https://numpy.org/doc/stable/reference/generated/numpy.tanh.html), used for the activation function.
- [PyTorch: RNN equations and shapes](https://docs.pytorch.org/docs/stable/generated/torch.nn.RNN.html), a reference for later PyTorch work. PyTorch exposes two bias vectors; this lesson uses one combined hidden bias.

No third-party diagram images or dataset downloads are required. All lesson figures are generated locally.
