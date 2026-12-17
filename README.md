# Graph-Based Traffic Simulation

A road network editor and real-time traffic simulator, written in Python for my A-level Computer Science project (72/75).

You draw roads and junctions on a grid. Cars then enter the network, find a route and drive it, keeping their distance, slowing for turns and stopping at traffic lights.

![Cars queuing at two junctions](docs/demo.gif)

## Features

- **Road editor:** click and drag to place or delete roads. Pieces rotate and join up automatically, including at corners.
- **Two-lane roads:** each road cell holds two one-way lanes, stored as edges in a directed graph.
- **Routing:** cars follow the shortest path between two ends of the network, found with my own implementation of Dijkstra's algorithm.
- **Vehicle behaviour:** cars accelerate, slow for turns and react to the car ahead.
- **Traffic lights:** each junction cycles through green, yellow and red for vertical and horizontal traffic.
- **Live controls:** sliders change the speed limit and how often cars arrive.
- **Accounts:** a login screen backed by SQLite.

Cars are coloured by speed, from red (stopped) through yellow to green (fast).

## Running it

This version is **Windows only**. It relies on the `py` launcher and a Windows-specific window setting. You need Python 3 with Tkinter, which the standard Windows installer includes.

```
git clone https://github.com/JackPope1/traffic-simulation.git
cd traffic-simulation
py -m pip install -r requirements.txt
py "Login System.py"
```

Create an account, log in and choose **Create New Simulation**. To skip the login and open the editor directly, run `py BaseTemplate.py 1 1`.

**Don't reuse a real password.** The login uses a simple hash I wrote for the project, which isn't secure.

### Try this first

1. Click **Junc**, then click a cell near the middle of the grid.
2. Click **Place Road** and drag outwards from the junction in each direction.
3. Click **Run**.

## How it works

The network is held at two levels. The visible grid is 40 x 40 road cells. Each road cell covers a 2 x 2 block of a finer 80 x 80 grid, which is what gives each road its two lanes. Placing a road adds directed edges between the finer cells, so the direction of travel is built into the graph.

When a car is due, the program:

1. finds cells with no incoming edges (entrances) and no outgoing edges (exits)
2. picks a random entrance and exit that are connected
3. runs Dijkstra's algorithm, using a heap as the priority queue
4. adds the car if its starting point is clear

While driving, each car looks up to five cells ahead for a junction or turn, and up to four for another car, and adjusts its speed.

| File | Purpose |
|---|---|
| `BaseTemplate.py` | The editor and simulation: `SimulationEditor`, `Graph`, `Car`, `TrafficLight`, `Button` and `Toolbar` |
| `Login System.py` | Login, account creation and the user menu |
| `creating database.py` | Creates the SQLite tables |

NetworkX is used to hold the graph and check that two points are connected. The shortest-path search is my own.

## Known limitations

- **Saved networks don't reload.** Saving writes the network to a JSON file, but opening it again starts with an empty grid.
- **Saving only works for one account.** A second user's first save fails because simulation IDs aren't unique across users.
- The speed limit slider only affects cars already on the road.
- Password hashing is for demonstration only.
