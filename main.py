"""
FastBox Delivery System Simulator
----------------------------------
Simulates one day of package delivery operations.
- Reads warehouse, agent, and package data from a JSON file
- Assigns each package to the nearest available agent (by Euclidean distance)
- Simulates pickup and delivery, computing total distance per agent
- Generates a report with packages delivered, total distance, and efficiency
- Optionally: random delays, ASCII route visualization, dynamic agent joining, CSV export
"""

import json
import math
import random
import csv
import sys
import os


# ──────────────────────────────────────────────
# UTILITY FUNCTIONS
# ──────────────────────────────────────────────

def euclidean(p1, p2):
    """Calculate Euclidean distance between two [x, y] points."""
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def load_data(filepath):
    """
    Load and parse the JSON input file.
    Supports both the base_case format (list-based agents/warehouses)
    and the test_case format (dict-based agents/warehouses).
    """
    with open(filepath, "r") as f:
        raw = json.load(f)

    # Normalize warehouses
    warehouses = {}
    raw_wh = raw.get("warehouses", [])
    if isinstance(raw_wh, dict):
        # Format: {"W1": [x, y], ...}
        for wid, loc in raw_wh.items():
            warehouses[wid] = loc
    else:
        # Format: [{"id": "W1", "location": [x, y]}, ...]
        for w in raw_wh:
            warehouses[w["id"]] = w["location"]

    # Normalize agents
    agents = {}
    raw_ag = raw.get("agents", [])
    if isinstance(raw_ag, dict):
        for aid, loc in raw_ag.items():
            agents[aid] = list(loc)
    else:
        for a in raw_ag:
            agents[a["id"]] = list(a["location"])

    # Normalize packages
    packages = []
    for p in raw.get("packages", []):
        # Support both "warehouse" and "warehouse_id" keys
        wid = p.get("warehouse") or p.get("warehouse_id")
        packages.append({
            "id": p["id"],
            "warehouse": wid,
            "destination": p["destination"]
        })

    return warehouses, agents, packages


# ──────────────────────────────────────────────
# CORE LOGIC: ASSIGNMENT
# ──────────────────────────────────────────────

def assign_packages(packages, agents, warehouses):
    """
    Assign each package to the nearest agent based on distance from
    agent's current position to the package's warehouse.

    Tie-breaking rule: if two agents are equidistant, prefer the agent
    with the lower ID (alphabetical order). This keeps results deterministic.

    Returns a dict: { agent_id: [list of package dicts] }
    """
    assignments = {aid: [] for aid in agents}

    for pkg in packages:
        wh_loc = warehouses[pkg["warehouse"]]

        # Find the nearest agent to this warehouse
        nearest_agent = None
        min_dist = float("inf")

        for aid in sorted(agents.keys()):  # sorted for deterministic tie-breaking
            dist = euclidean(agents[aid], wh_loc)
            if dist < min_dist:
                min_dist = dist
                nearest_agent = aid

        assignments[nearest_agent].append(pkg)

    return assignments


# ──────────────────────────────────────────────
# CORE LOGIC: SIMULATION
# ──────────────────────────────────────────────

def simulate_deliveries(assignments, agents, warehouses, use_delays=False):
    """
    Simulate each agent picking up and delivering their assigned packages.

    Routing logic:
    - Agent starts at their initial position.
    - For each package (in assigned order):
        1. Travel from current position → warehouse
        2. Travel from warehouse → destination
        3. Current position is updated to destination after delivery
    - Total distance = sum of all legs traveled.
    - Efficiency = total_distance / packages_delivered
      (lower is better — fewer km per package)

    Optional: add a random delay (0–10 minutes, represented as extra
    distance units of 0.0–5.0) to simulate real-world unpredictability.
    """
    report = {}

    for aid, pkgs in assignments.items():
        current_pos = list(agents[aid])  # agent's starting position
        total_distance = 0.0
        delivered = []

        for pkg in pkgs:
            wh_loc = warehouses[pkg["warehouse"]]
            dest = pkg["destination"]

            # Leg 1: agent → warehouse (pickup)
            leg1 = euclidean(current_pos, wh_loc)
            # Leg 2: warehouse → destination (delivery)
            leg2 = euclidean(wh_loc, dest)

            trip_distance = leg1 + leg2

            # Bonus: random delivery delay adds a small distance penalty
            if use_delays:
                delay_penalty = random.uniform(0, 5.0)
                trip_distance += delay_penalty
                print(f"  [DELAY] {aid} → {pkg['id']}: +{delay_penalty:.2f} units delay")

            total_distance += trip_distance
            current_pos = list(dest)  # agent is now at the destination
            delivered.append(pkg["id"])

        packages_delivered = len(delivered)
        efficiency = round(total_distance / packages_delivered, 2) if packages_delivered > 0 else 0.0

        report[aid] = {
            "packages_delivered": packages_delivered,
            "packages": delivered,
            "total_distance": round(total_distance, 2),
            "efficiency": efficiency
        }

    return report


# ──────────────────────────────────────────────
# BONUS: FIND BEST AGENT
# ──────────────────────────────────────────────

def find_best_agent(report):
    """
    Best agent = lowest efficiency score (least distance per package).
    If an agent delivered 0 packages, they are excluded.
    Tie-breaking: alphabetically lower agent ID wins.
    """
    eligible = {
        aid: data for aid, data in report.items()
        if data["packages_delivered"] > 0
    }
    if not eligible:
        return None

    best = min(
        sorted(eligible.keys()),  # sort first for tie-breaking
        key=lambda aid: eligible[aid]["efficiency"]
    )
    return best


# ──────────────────────────────────────────────
# BONUS 1: ASCII ROUTE VISUALIZATION
# ──────────────────────────────────────────────

def ascii_map(agents, warehouses, packages, assignments, grid_size=20):
    """
    Render a simple ASCII map of agents (A), warehouses (W),
    and package destinations (D) on a scaled grid.
    """
    print("\n" + "=" * 50)
    print("         ASCII ROUTE MAP")
    print("=" * 50)

    # Collect all coordinates to determine scale
    all_points = []
    for loc in agents.values():
        all_points.append(loc)
    for loc in warehouses.values():
        all_points.append(loc)
    for pkg in packages:
        all_points.append(pkg["destination"])

    max_x = max(p[0] for p in all_points) or 1
    max_y = max(p[1] for p in all_points) or 1

    def scale(point):
        sx = int(point[0] / max_x * (grid_size - 1))
        sy = int(point[1] / max_y * (grid_size - 1))
        return sx, sy

    grid = [["." for _ in range(grid_size)] for _ in range(grid_size)]

    # Place destinations
    for pkg in packages:
        sx, sy = scale(pkg["destination"])
        grid[grid_size - 1 - sy][sx] = "D"

    # Place warehouses
    for wid, loc in warehouses.items():
        sx, sy = scale(loc)
        grid[grid_size - 1 - sy][sx] = wid[1]  # "1", "2", etc.

    # Place agents
    for aid, loc in agents.items():
        sx, sy = scale(loc)
        grid[grid_size - 1 - sy][sx] = aid[1]  # "1", "2", etc.

    for row in grid:
        print(" ".join(row))

    print("\nLegend: [A#]=Agent  [W#]=Warehouse  [D]=Destination  [.]=Empty")
    print("=" * 50 + "\n")


# ──────────────────────────────────────────────
# BONUS 2: DYNAMIC AGENT JOINING MID-DAY
# ──────────────────────────────────────────────

def add_dynamic_agent(agents, assignments, undelivered_packages, warehouses):
    """
    Simulate a new agent joining mid-day and taking on undelivered packages.
    The new agent spawns at a random location and is assigned remaining packages.
    """
    new_id = f"A{len(agents) + 1}_late"
    new_loc = [random.randint(0, 100), random.randint(0, 100)]
    agents[new_id] = new_loc
    assignments[new_id] = []

    print(f"\n[DYNAMIC AGENT] {new_id} joined at {new_loc}")

    # Re-assign undelivered packages to the new agent (nearest wins)
    for pkg in undelivered_packages:
        wh_loc = warehouses[pkg["warehouse"]]
        # Compare new agent vs existing agents for this package
        nearest = new_id
        min_dist = euclidean(new_loc, wh_loc)
        for aid, loc in agents.items():
            if aid == new_id:
                continue
            d = euclidean(loc, wh_loc)
            if d < min_dist:
                min_dist = d
                nearest = aid
        assignments[nearest].append(pkg)
        print(f"  → {pkg['id']} reassigned to {nearest}")

    return agents, assignments


# ──────────────────────────────────────────────
# BONUS 3: EXPORT TOP PERFORMER TO CSV
# ──────────────────────────────────────────────

def export_csv(report, best_agent, output_path="top_performer.csv"):
    """Export the best agent's stats to a CSV file."""
    data = report[best_agent]
    with open(output_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Agent", "Packages Delivered", "Total Distance", "Efficiency Score"])
        writer.writerow([
            best_agent,
            data["packages_delivered"],
            data["total_distance"],
            data["efficiency"]
        ])
    print(f"[CSV] Top performer exported to {output_path}")


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

def run(input_file, use_delays=False, show_ascii=False, dynamic_agent=False, export_top_csv=False):
    """
    Full simulation pipeline:
    1. Load data
    2. Assign packages to nearest agents
    3. Simulate deliveries
    4. Generate and save report
    5. Run optional bonus features
    """
    print(f"\n{'='*50}")
    print(f"  FastBox Delivery Simulator")
    print(f"  Input: {input_file}")
    print(f"{'='*50}\n")

    # Step 1: Load data
    warehouses, agents, packages = load_data(input_file)
    print(f"Loaded: {len(warehouses)} warehouses, {len(agents)} agents, {len(packages)} packages")

    # Bonus: Dynamic agent joining (adds agent before assignment)
    if dynamic_agent:
        new_id = f"A{len(agents) + 1}_late"
        new_loc = [random.randint(0, 100), random.randint(0, 100)]
        agents[new_id] = new_loc
        print(f"[DYNAMIC AGENT] {new_id} joined at {new_loc} before assignment")

    # Step 2: Assign packages
    assignments = assign_packages(packages, agents, warehouses)
    print("\nPackage Assignments:")
    for aid, pkgs in assignments.items():
        ids = [p["id"] for p in pkgs]
        print(f"  {aid} → {ids if ids else '(none)'}")

    # Bonus: ASCII map
    if show_ascii:
        ascii_map(agents, warehouses, packages, assignments)

    # Step 3: Simulate
    print("\nSimulating deliveries...")
    report = simulate_deliveries(assignments, agents, warehouses, use_delays=use_delays)

    # Step 4: Find best agent and finalize report
    best = find_best_agent(report)

    # Build the clean output report (matching assignment spec)
    output_report = {}
    for aid, data in report.items():
        output_report[aid] = {
            "packages_delivered": data["packages_delivered"],
            "total_distance": data["total_distance"],
            "efficiency": data["efficiency"]
        }
    output_report["best_agent"] = best

    # Step 5: Print and save report
    print("\n── Delivery Report ──")
    for aid, data in report.items():
        print(f"  {aid}: delivered={data['packages_delivered']}, "
              f"distance={data['total_distance']:.2f}, "
              f"efficiency={data['efficiency']:.2f}, "
              f"packages={data['packages']}")
    print(f"\n  ★ Best Agent: {best}")

    # Determine output filename
    base = os.path.splitext(os.path.basename(input_file))[0]
    report_file = f"report_{base}.json"
    with open(report_file, "w") as f:
        json.dump(output_report, f, indent=2)
    print(f"\n[SAVED] Report written to {report_file}")

    # Bonus: Export CSV
    if export_top_csv and best:
        csv_file = f"top_performer_{base}.csv"
        export_csv(report, best, output_path=csv_file)

    # Validate: total packages delivered must match input count
    total_delivered = sum(d["packages_delivered"] for d in report.values())
    assert total_delivered == len(packages), (
        f"Mismatch! Delivered {total_delivered} but expected {len(packages)}"
    )
    print(f"\n✓ Validation passed: all {len(packages)} packages delivered.")

    return output_report


# ──────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────

if __name__ == "__main__":
    # Default to base_case.json; override with command-line argument
    input_file = sys.argv[1] if len(sys.argv) > 1 else "data.json"

    # Toggle bonus features here (or pass as args for extension)
    run(
        input_file,
        use_delays=False,       # Bonus: random delays
        show_ascii=True,        # Bonus: ASCII map
        dynamic_agent=False,    # Bonus: new agent mid-day
        export_top_csv=True     # Bonus: export top performer CSV
    )
