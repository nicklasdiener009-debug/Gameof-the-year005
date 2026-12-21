# Large test factories

    python3 bigfactory.py <content folder> --machines 40000 --seed 1 --out factory.json
    CONTENT=<content folder> python3 -m pytest .

Makes a working factory from the real content: machines with recipe and place, lines between ports, and the amounts each part should produce. The same content, seed and size give the same file. 40,000 machines take about 3 seconds.

The file has one machine or line per row:

- `machines`: number, kind, site, position of the middle of the floor in cm, recipe, resource or fuel.
- `lines`: one item from all its makers to all its users, as [machine, port] pairs. `pieces` is the number of belt or pipe pieces when each piece is as long as allowed; `mergers` and `splitters` are needed to join and split. Routes are not drawn: a line gives its ends, not its path.
- `cells`: groups that make one product, with the power line and the flow of every item.
- `expected_per_min`: what the whole factory delivers once it runs evenly. The game must match this within 1%.

Limits: best belts, machines without better tiers, 100% purity, no lifts or carts. Generators are sized for the average load; `max_w` tells the peak. The plan of a cell uses a solver, so use the versions in `content-checker/requirements.txt` if files from two computers must be identical.
