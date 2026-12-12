# Bacterial Competition Simulator

This project uses a Python agent-based model to explore how spatial organization and local cell interactions affect type VI secretion system (T6SS)-mediated bacterial competition. Inspired by the course's Boids simulation, it represents attackers and targets as individual agents on a square, two-dimensional surface.

## Team contributions

| Team member | Project Report 1 | Project Report 2 |
| --- | --- | --- |
| Yunlu Sun | Implemented cell state, coordinates, and movement in `src/bacterium.py` and `src/datatypes.py`. | Implemented attack eligibility and cumulative damage in `src/interactions.py`, tracked and updated attack cooldowns in `src/bacterium.py` and `src/environment.py`, and added integrity checks for division in `src/divison.py`. |
| Shengxuan Quan | Implemented environment updates and population initialization in `src/environment.py` and `src/initialization.py`, and the initial contact detection and killing rules in `src/interactions.py`. | Added the three starting layouts in `src/initialization.py`, crowding-based slowdown in `src/environment.py`, and settings for both in `examples/basic_simulation.py`. |
| Houle Chen | Connected the simulation loop and animation in `src/simulation.py` and `src/visualization.py`, and wired them into `examples/basic_simulation.py`. | Implemented energy recovery, growth, and timed division in `src/divison.py`, integrated those updates in `src/environment.py`, added the energy cost of attacks in `src/interactions.py`, and wrote `examples/simulation_with_division.py`. |

The team discussed the overall design, integration, and testing together.

## Model overview

The simulator tracks how movement, growth, division, and contact-based attacks change the positions and population sizes of attackers and targets over time.

- **Movement and spatial organization.** Cells move in runs with random direction changes and turn inward at the boundaries. Starting positions can be uniform, concentrated in one mixed cluster, or split into separate attacker and target clusters. Optional rules slow cells in crowded neighborhoods or inside circular slow zones.
- **Energy, growth, and division.** Cells replenish energy and spend it on growth. Nearby living cells reduce energy intake. Eligible cells enter a timed division stage after reaching a growth threshold, then produce a daughter cell of the same type. Dividing cells stay still, and nearby dead cells can delay the start of attacker division.
- **Contact-based attacks.** Attacks require an attacker and a target within contact distance. The attacker must have enough energy, be past its cooldown, and be outside the division stage. Each attack consumes energy and reduces target integrity. Targets die when integrity reaches zero or below. Low integrity also prevents division.
- **Snapshots and visualization.** The simulator saves the initial state and a separate snapshot after each update. Animations show living attackers in red, living targets in green, and dead cells in gray until their clearance time expires. The default clearance time is 10 simulation seconds.

Each step updates movement, clears expired dead cells, advances energy and division, adds daughter cells, and then checks contacts and resolves attacks.

## Run the examples

From the repository root, install the dependencies and run the basic demo.

```sh
python -m pip install -r requirements.txt
python -m examples.basic_simulation
```

The basic demo starts with 25 attackers and 25 targets in a uniform layout with circular slow zones. It prints final cell counts and writes `outputs/basic_simulation.mp4`. To try a different starting layout or enable crowding-based slowdown, edit the settings in [`examples/basic_simulation.py`](examples/basic_simulation.py).

Run the division demo to report the number of daughter cells and the time of the first completed division, if one occurs.

```sh
python -m examples.simulation_with_division
```

The division demo writes `outputs/simulation_with_division.mp4`.

Run the automated tests from the repository root.

```sh
python -m unittest discover -s tests
```

Some tests still use earlier attack settings, division function signatures, and dead-cell clearance timings, so the full suite currently reports failures.

## Repository layout

| Path | Contents |
| --- | --- |
| `src/bacterium.py`, `src/datatypes.py` | Cell state, movement, and coordinate types |
| `src/initialization.py`, `src/environment.py` | Initial layouts, spatial rules, and time-step updates |
| `src/interactions.py`, `src/divison.py` | Contact detection, attack rules, energy, and division |
| `src/simulation.py`, `src/visualization.py` | Snapshot generation and animation rendering |
| `examples/`, `tests/` | Runnable demos and automated tests |

## Discussion

The model links population changes to individual encounters. Starting layouts and movement rules shape which cells come into contact. A contact can reduce a target's integrity without killing it, and low integrity can prevent division. Population trajectories therefore reflect both cell deaths and changes in how often new cells are produced.

The demo animations illustrate how these rules play out in individual runs. When an attacker encounters multiple eligible targets in one time step, processing order determines which target it attacks before its cooldown starts. This ordering effect and the choice of uncalibrated parameters limit how far the demo outcomes can be generalized to real bacterial populations.
