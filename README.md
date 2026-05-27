# FastBox Delivery System Simulator

A Python logistics simulator for the FastBox fictional delivery company.
Simulates one day of operations — assigning packages to agents, computing travel distances, and reporting performance.

---

## How It Works

1. **Load** warehouse, agent, and package data from a JSON file
2. **Assign** each package to the nearest agent (Euclidean distance from agent → warehouse)
3. **Simulate** deliveries: agent travels warehouse → destination for each package
4. **Report** packages delivered, total distance, and efficiency per agent
5. **Save** results to `report_<input>.json`

---

## Usage

```bash
python main.py data.json
```

Replace `data.json` with any compatible input file (e.g. `test_case_1.json`).

---

## Input Format

Supports two JSON formats:

**Format A** (dict-based, used by test cases):
```json
{
  "warehouses": { "W1": [0, 0], "W2": [50, 75] },
  "agents":     { "A1": [5, 5], "A2": [60, 60] },
  "packages": [
    { "id": "P1", "warehouse": "W1", "destination": [30, 40] }
  ]
}
```

**Format B** (list-based, base case format):
```json
{
  "warehouses": [{"id": "W1", "location": [0, 0]}],
  "agents":     [{"id": "A1", "location": [5, 5]}],
  "packages":   [{"id": "P1", "warehouse_id": "W1", "destination": [30, 40]}]
}
```

---

## Output

Report saved to `report_<filename>.json`:

```json
{
  "A1": { "packages_delivered": 2, "total_distance": 85.32, "efficiency": 42.66 },
  "A2": { "packages_delivered": 2, "total_distance": 120.12, "efficiency": 60.06 },
  "A3": { "packages_delivered": 1, "total_distance": 14.14, "efficiency": 14.14 },
  "best_agent": "A3"
}
```

**Efficiency** = `total_distance / packages_delivered` — lower is better.

---

## Logic Assumptions

- **Distance metric**: Euclidean (`sqrt((x2-x1)² + (y2-y1)²)`)
- **Assignment**: Each package independently goes to the nearest agent by distance from agent's *starting position* to the package's warehouse
- **Routing**: Agent visits warehouses sequentially in assignment order; position updates after each delivery to the destination
- **Tie-breaking**: When two agents are equidistant from a warehouse, the alphabetically lower agent ID is preferred (deterministic results)
- **Best agent**: Agent with the lowest efficiency score (least distance per package); agents with 0 deliveries are excluded
- **Validation**: Total packages delivered must equal total packages in input

---

## Bonus Features

Toggle these in `main.py` inside the `run()` call:

| Feature | Flag | Description |
|---|---|---|
| Random delays | `use_delays=True` | Adds 0–5 distance units of delay per package |
| ASCII map | `show_ascii=True` | Prints a 20×20 grid showing agents, warehouses, destinations |
| Dynamic agent | `dynamic_agent=True` | New agent joins before assignment, nearest wins |
| CSV export | `export_top_csv=True` | Saves best agent stats to `top_performer_<file>.csv` |

---

## Running All Test Cases

```bash
for i in $(seq 1 10); do
  python main.py test_case_$i.json
done
```

---

## Requirements

No external libraries required — uses only Python standard library (`json`, `math`, `random`, `csv`, `sys`, `os`).

Python 3.7+ recommended.
