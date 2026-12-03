# Heely-Analysis

CS 351 final project by Conor Vahey, Felicity Chin, and Oscar Yaun. We find the Heelys route with the fewest pushes (downhill = 0, flat or uphill = 1) and compare Dijkstra's algorithm with ALT.

The final report is report/final_report.pdf.

## Setup

Needs Python 3.10 or newer. From the repo folder run:

    pip install -r requirements.txt

Also needs an updated version of R with ggplot/tidyverse installed. 

## Tests

From the repo folder run:

    python -m pytest -q

You can also open tests/test_correctness.py in VS Code and press Run. There are 17 tests covering Dijkstra (hand-checked map, brute force, optimality check), ALT (matches Dijkstra, landmark guess never overestimates), and the other files.

## Making the results and figures

From the repo folder run this file:

    python heely/experiment.py

experiment.py writes the data (queries.csv, preprocessing.csv, k_sweep.csv). 

Then open and run all, the rmd located in the main folder.

    plot_ggplot.rmd

This is where all of the visualizations were made in R. 

## Data

There is no downloaded data. Every map is generated from a seed in heely/graph.py, so rerunning gives the same maps, queries, and node counts (only the times change between computers). Sizes are 10x10 to 100x100 grids (100 to 10,000 nodes), 3 maps per size, 20 queries per map.

## Folders

/heely contains the map generator, Dijkstra, ALT, and the code that runs the experiments and makes the figures

/tests contains our tests

/results contains the data and figures used in the report

/report contains the final report, the progress report, and the analysis draft
