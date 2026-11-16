# Heely-Analysis

CS 351 Analysis of Algorithms, Fall 2026. The Wheel Ones: Conor Vahey, Felicity Chin, Oscar Yaun.

Finding the best Heelys route across a hilly map. Rolling downhill costs 0 and every flat or
uphill step costs 1 (a "push"), so the best route has the fewest pushes. We compare Dijkstra's
algorithm with ALT (A* search with Landmarks and the Triangle inequality).

Final report: `report/final_report.pdf` (LaTeX source: `report/final_report.tex`).

## Setup

Python 3.10 or newer. No build step. From the repo folder:

    pip install -r requirements.txt

(matplotlib for the figures, pytest for the tests; the algorithms use only the Python standard library)

## Run the tests

From the repo folder:

    python -m pytest -q

or open `tests/test_correctness.py` in VS Code and press Run. 17 tests, about one second:

- Dijkstra: a hand-checked 3x3 map, brute force on every start/goal pair of five tiny grids,
  a direct check that its distances are shortest on grids up to 60x60, and a check that
  every route is a real path with the reported cost
- ALT: same cost as Dijkstra on 120 queries, valid routes, and a check that the landmark
  guess never overestimates and is consistent on every edge
- graph.py, experiment.py and plot.py produce what they should

## Reproduce every figure and table in the report

From the repo folder, in this order:

    python heely/experiment.py
    python heely/plot.py
    python heely/visualize.py

| Command | Writes | Used in the report |
|---|---|---|
| `experiment.py` (~5 s) | `results/queries.csv`, `results/preprocessing.csv`, `results/k_sweep.csv` | all data |
| `plot.py` | `results/fig1_query_time.png` | Figure 1 |
| | `results/fig2_nodes_settled.png` | Figure 2 |
| | `results/fig3_preprocessing.png` | Figure 4 |
| | `results/fig4_k_sweep.png` | Figure 5 |
| | `results/summary.txt` | Tables 1 and 2 |
| `visualize.py` | `results/fig5_search_area.png` | Figure 3 |

Then rebuild the PDF (needs a LaTeX install, or upload `report/` and `results/` to Overleaf):

    cd report
    pdflatex final_report.tex
    pdflatex final_report.tex

## Data

There are no downloaded datasets. Every map is made by the generator in `heely/graph.py`
from a seed, so the inputs are fully reproducible:

- Main comparison: grid sizes n = 10, 14, 20, 32, 50, 71, 100 (100 to 10,000 nodes),
  3 maps per size with seeds 1000n, 1000n+1, 1000n+2, and 20 start/goal pairs per map
  drawn from a random generator seeded with 0. ALT uses k = 4 landmarks.
- Landmark sweep: the three 10,000-node maps, 20 start/goal pairs per map (seeds 1, 2, 3),
  k = 1, 2, 4, 8, 16.

The CSVs in `results/` are the exact data in the report. Rerunning gives the same maps,
queries, costs and node counts; only the timings change from computer to computer.

## Folders

- `heely/graph.py`: map generator (n x n grid, random hills, 0/1 edge costs)
- `heely/dijkstra.py`: Dijkstra with a binary heap
- `heely/alt.py`: ALT (landmark selection, setup, A* query)
- `heely/experiment.py`: runs every experiment, writes `results/*.csv`
- `heely/plot.py`, `heely/visualize.py`: make every figure from the CSVs
- `tests/test_correctness.py`: the tests
- `results/`: data and figures used in the report
- `report/`: final report, plus the checkpoint progress report and analysis draft
