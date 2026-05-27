import json
import math
import random
import csv
import sys
import os


def euclidean(p1, p2):
    # straight line distance between two points
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def load_data(filepath):
    # read the json file and convert everything into a consistent format
    # the base case uses lists, test cases use dicts, so we handle both
    with open(filepath, "r") as f:
        raw = json.load(f)

    warehouses = {}
    raw_wh = raw.get("warehouses", [])
    if isinstance(raw_wh, dict):
        for wid, loc in raw_wh.items():
            warehouses[wid] = loc
    else:
        for w in raw_wh:
            warehouses[w["id"]] = w["location"]

    agents = {}
    raw_ag = raw.get("agents", [])
    if isinstance(raw_ag, dict):
        for aid, loc in raw_ag.items():
            agents[aid] = list(loc)
    else:
        for a in raw_ag:
            agents[a["id"]] = list(a["location"])

    packages = []
    for p in raw.get("packages", []):
        # some files use "warehouse", others use "warehouse_id"
        wid = p.get("warehouse") or p.get("warehouse_id")
        packages.append({
            "id": p["id"],
            "warehouse": wid,
            "destination": p["destination"]
        })

    return warehouses, agents, packages


def assign_packages(packages, agents, warehouses):
    # for each package, find which agent is closest to its warehouse
    # if two agents are the same distance away, pick the one with the lower id
    assignments = {aid: [] for aid in agents}

    for pkg in packages:
        wh_loc = warehouses[pkg["warehouse"]]
        nearest_agent = None
        min_dist = float("inf")

        for aid in sorted(agents.keys()):
            dist = euclidean(agents[aid], wh_loc)
            if dist < min_dist:
                min_dist = dist
                nearest_agent = aid

        assignments[nearest_agent].append(pkg)

    return assignments


def simulate_deliveries(assignments, agents, warehouses, use_delays=False):
    # each agent travels from their start -> warehouse -> destination for every package
    # after dropping off, they stay at the destination before going to the next one
    report = {}

    for aid, pkgs in assignments.items():
        current_pos = list(agents[aid])
        total_distance = 0.0
        delivered = []

        for pkg in pkgs:
            wh_loc = warehouses[pkg["warehouse"]]
            dest = pkg["destination"]

            leg1 = euclidean(current_pos, wh_loc)  # go pick up
            leg2 = euclidean(wh_loc, dest)          # go deliver
            trip_distance = leg1 + leg2

            if use_delays:
                # add a small random delay to simulate real world slowdowns
                delay = random.uniform(0, 5.0)
                trip_distance += delay
                print(f"  [DELAY] {aid} on {pkg['id']}: +{delay:.2f} units")

            total_distance += trip_distance
            current_pos = list(dest)
            delivered.append(pkg["id"])

        count = len(delivered)
        efficiency = round(total_distance / count, 2) if count > 0 else 0.0

        report[aid] = {
            "packages_delivered": count,
            "packages": delivered,
            "total_distance": round(total_distance, 2),
            "efficiency": efficiency
        }

    return report


def find_best_agent(report):
    # best agent = lowest efficiency (shortest distance per package)
    # skip agents who didn't deliver anything
    eligible = {aid: data for aid, data in report.items() if data["packages_delivered"] > 0}
    if not eligible:
        return None

    return min(sorted(eligible.keys()), key=lambda aid: eligible[aid]["efficiency"])


def ascii_map(agents, warehouses, packages, grid_size=20):
    # draw a rough map on screen so you can see where everyone is
    print("\n" + "=" * 50)
    print("           ASCII ROUTE MAP")
    print("=" * 50)

    all_points = list(agents.values()) + list(warehouses.values()) + [p["destination"] for p in packages]
    max_x = max(p[0] for p in all_points) or 1
    max_y = max(p[1] for p in all_points) or 1

    def scale(point):
        sx = int(point[0] / max_x * (grid_size - 1))
        sy = int(point[1] / max_y * (grid_size - 1))
        return sx, sy

    grid = [["." for _ in range(grid_size)] for _ in range(grid_size)]

    for pkg in packages:
        sx, sy = scale(pkg["destination"])
        grid[grid_size - 1 - sy][sx] = "D"

    for wid, loc in warehouses.items():
        sx, sy = scale(loc)
        grid[grid_size - 1 - sy][sx] = wid[1]

    for aid, loc in agents.items():
        sx, sy = scale(loc)
        grid[grid_size - 1 - sy][sx] = aid[1]

    for row in grid:
        print(" ".join(row))

    print("\nLegend: number = agent or warehouse id  |  D = delivery spot  |  . = empty")
    print("=" * 50 + "\n")


def add_dynamic_agent(agents, assignments, undelivered_packages, warehouses):
    # a new agent shows up mid-day at a random spot and takes over unassigned packages
    new_id = f"A{len(agents) + 1}_late"
    new_loc = [random.randint(0, 100), random.randint(0, 100)]
    agents[new_id] = new_loc
    assignments[new_id] = []

    print(f"\n[NEW AGENT] {new_id} arrived at {new_loc}")

    for pkg in undelivered_packages:
        wh_loc = warehouses[pkg["warehouse"]]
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
        print(f"  {pkg['id']} went to {nearest}")

    return agents, assignments


def export_csv(report, best_agent, output_path="top_performer.csv"):
    # save the winner's stats to a csv file
    data = report[best_agent]
    with open(output_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Agent", "Packages Delivered", "Total Distance", "Efficiency Score"])
        writer.writerow([best_agent, data["packages_delivered"], data["total_distance"], data["efficiency"]])
    print(f"[CSV] Saved to {output_path}")


def run(input_file, use_delays=False, show_ascii=False, dynamic_agent=False, export_top_csv=False):
    print(f"\n{'='*50}")
    print(f"  FastBox Delivery Simulator")
    print(f"  File: {input_file}")
    print(f"{'='*50}\n")

    warehouses, agents, packages = load_data(input_file)
    print(f"Loaded {len(warehouses)} warehouses, {len(agents)} agents, {len(packages)} packages")

    if dynamic_agent:
        new_id = f"A{len(agents) + 1}_late"
        new_loc = [random.randint(0, 100), random.randint(0, 100)]
        agents[new_id] = new_loc
        print(f"[NEW AGENT] {new_id} joined at {new_loc}")

    assignments = assign_packages(packages, agents, warehouses)
    print("\nAssignments:")
    for aid, pkgs in assignments.items():
        ids = [p["id"] for p in pkgs]
        print(f"  {aid} -> {ids if ids else 'nothing'}")

    if show_ascii:
        ascii_map(agents, warehouses, packages)

    print("\nRunning simulation...")
    report = simulate_deliveries(assignments, agents, warehouses, use_delays=use_delays)

    best = find_best_agent(report)

    output_report = {}
    for aid, data in report.items():
        output_report[aid] = {
            "packages_delivered": data["packages_delivered"],
            "total_distance": data["total_distance"],
            "efficiency": data["efficiency"]
        }
    output_report["best_agent"] = best

    print("\n--- Results ---")
    for aid, data in report.items():
        print(f"  {aid}: {data['packages_delivered']} packages | distance: {data['total_distance']:.2f} | efficiency: {data['efficiency']:.2f} | {data['packages']}")
    print(f"\n  Best Agent: {best}")

    base = os.path.splitext(os.path.basename(input_file))[0]
    report_file = f"report_{base}.json"
    with open(report_file, "w") as f:
        json.dump(output_report, f, indent=2)
    print(f"\nReport saved to {report_file}")

    if export_top_csv and best:
        export_csv(report, best, output_path=f"top_performer_{base}.csv")

    total_delivered = sum(d["packages_delivered"] for d in report.values())
    assert total_delivered == len(packages), f"Something went wrong: delivered {total_delivered} but expected {len(packages)}"
    print(f"All {len(packages)} packages delivered successfully.")

    return output_report


if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else "data.json"

    run(
        input_file,
        use_delays=False,
        show_ascii=True,
        dynamic_agent=False,
        export_top_csv=True
    )
