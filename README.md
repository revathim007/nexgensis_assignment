# FastBox Delivery System

A simple Python simulator for a one-day delivery operation.

## What it does

- Reads warehouses, agents, and packages from a JSON file
- Figures out which agent is closest to each package's warehouse and assigns it to them
- Simulates the agent going to pick up and then deliver each package
- Calculates total distance and efficiency for each agent
- Saves a report and shows who performed best

## How to run

```bash
python main.py data.json
```

You can also pass any test case:

```bash
python main.py test_case_1.json
```

## What the output looks like

```json
{
  "A1": { "packages_delivered": 2, "total_distance": 85.32, "efficiency": 42.66 },
  "A2": { "packages_delivered": 2, "total_distance": 120.12, "efficiency": 60.06 },
  "A3": { "packages_delivered": 1, "total_distance": 14.14, "efficiency": 14.14 },
  "best_agent": "A3"
}
```

Efficiency is distance divided by packages — lower means the agent covered less ground per delivery.

## Bonus features

Inside `main.py` at the bottom, you can turn these on or off:

- `use_delays` — adds a small random delay to each delivery
- `show_ascii` — prints a rough map of where everyone is
- `dynamic_agent` — a new agent joins before packages are assigned
- `export_top_csv` — saves the best agent's stats to a CSV file

## No external libraries needed

Only uses Python's built-in modules. Works with Python 3.7+.
