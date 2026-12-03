import os
import csv
import math
from datetime import datetime, timedelta
import pandas as pd
import matplotlib.pyplot as plt


DATA_DIR = "data"
ZONES_FILE = os.path.join(DATA_DIR, "zones.csv")
INVENTORY_FILE = os.path.join(DATA_DIR, "inventory.csv")
DISPATCHES_FILE = os.path.join(DATA_DIR, "dispatches.csv")

INVENTORY_FIELDS = ["item_id", "item_name", "unit", "available_qty", "required_per_1000"]
ZONES_FIELDS = ["zone_id", "zone_name", "severity", "vulnerability", "population", "accessibility", "days_since_drop"]
DISPATCH_FIELDS = ["dispatch_id", "zone_id", "item_id", "allocated_qty", "dispatch_time", "eta_time"]


def load_csv(filepath):
    data = []
    try:
        with open(filepath, mode="r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                data.append(row)
    except FileNotFoundError:
        print(f"[Error] File '{filepath}' not found.")
    return data


def save_csv(filepath, fieldnames, data):
    try:
        with open(filepath, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
    except Exception as e:
        print(f"[Error] Failed to write to '{filepath}': {e}")


def get_valid_int(prompt, min_val=None, max_val=None):
    while True:
        try:
            val = int(input(prompt).strip())
            if min_val is not None and val < min_val:
                print(f"  [!] Must be at least {min_val}.")
                continue
            if max_val is not None and val > max_val:
                print(f"  [!] Must not exceed {max_val}.")
                continue
            return val
        except ValueError:
            print("  [!] Invalid input. Please enter a whole integer.")


def get_valid_str(prompt):
    while True:
        val = input(prompt).strip()
        if val:
            return val
        print("  [!] Input cannot be blank.")


def calculate_urgency_score(zone):
    #(Severity * 0.35) + (Vulnerability * 0.25) + ((Population / (Accessibility * 1000)) * 0.20) + (Days * 0.20)
    severity = float(zone["severity"])
    vulnerability = float(zone["vulnerability"])
    population = float(zone["population"])
    accessibility = max(float(zone["accessibility"]), 1.0)
    days = float(zone["days_since_drop"])

    score = (
        (severity * 0.35) +
        (vulnerability * 0.25) +
        ((population / (accessibility * 1000.0)) * 0.20) +
        (days * 0.20)
    )
    return round(score, 2)


def run_allocation_engine(zones, inventory):

    for zone in zones:
        zone["urgency_score"] = calculate_urgency_score(zone)

    sorted_zones = sorted(zones, key=lambda z: z["urgency_score"], reverse=True)
    allocations = []

    for item in inventory:
        item_id = item["item_id"]
        avail_qty = float(item["available_qty"])
        req_per_k = float(item["required_per_1000"])

        total_demand = sum((float(z["population"]) / 1000.0) * req_per_k for z in sorted_zones)

        for zone in sorted_zones:
            zone_demand = (float(zone["population"]) / 1000.0) * req_per_k

            if total_demand > avail_qty and total_demand > 0:
                allocated = math.floor((zone_demand / total_demand) * avail_qty)
            else:
                allocated = math.floor(zone_demand)

            unmet = max(0, math.ceil(zone_demand - allocated))

            allocations.append({
                "zone_id": zone["zone_id"],
                "zone_name": zone["zone_name"],
                "urgency_score": zone["urgency_score"],
                "item_id": item_id,
                "item_name": item["item_name"],
                "allocated_qty": allocated,
                "unmet_demand": unmet,
                "accessibility": zone["accessibility"]
            })

    return allocations


def calculate_eta(accessibility_index, base_hours=2.0):
    acc = int(accessibility_index)
    delay_hours = (5 - acc) * 2.0 
    total_hours = base_hours + delay_hours

    now = datetime.now()
    eta = now + timedelta(hours=total_hours)

    return now.strftime("%Y-%m-%d %H:%M"), eta.strftime("%Y-%m-%d %H:%M")


def generate_pandas_report(zones):
    if not zones:
        print("[!] No zone data available for reporting.")
        return

    df = pd.DataFrame(zones)
    numeric_cols = ["severity", "vulnerability", "population", "accessibility", "days_since_drop"]
    df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric)

    print("\n" + "=" * 50)
    print(" PANDAS STATISTICAL SUMMARY: REGIONAL RISK PROFILE ")
    print("=" * 50)
    summary = df.groupby("severity")[["population", "days_since_drop", "vulnerability"]].mean().reset_index()
    print(summary.to_string(index=False))
    print("=" * 50)


def render_matplotlib_charts(allocations):
    """Renders visual graphs using Matplotlib."""
    df = pd.DataFrame(allocations)
    if df.empty:
        print("[!] No allocations available to visualize.")
        return

    grouped = df.groupby("zone_name")[["allocated_qty", "unmet_demand"]].sum()

    plt.figure(figsize=(9, 5))
    grouped.plot(kind="bar", stacked=True, color=["#2ca02c", "#d62728"], ax=plt.gca())
    plt.title("Disaster Relief Supply Allocation vs. Unmet Demand")
    plt.xlabel("Disaster Zone")
    plt.ylabel("Supply Units")
    plt.legend(["Allocated Quantity", "Unmet Demand"])
    plt.grid(axis="y", linestyle="--", alpha=0.7)
    plt.tight_layout()
    plt.show()


def register_new_zone(zones):
    print("\n--- Register New Disaster Zone ---")
    zone_id = f"Z{101 + len(zones)}"
    zone_name = get_valid_str("Enter Zone Name: ")
    severity = get_valid_int("Enter Severity Rating (1-10): ", 1, 10)
    vulnerability = get_valid_int("Enter Vulnerability Index (1-10): ", 1, 10)
    population = get_valid_int("Enter Total Population: ", 1, 1000000)
    accessibility = get_valid_int("Enter Road Accessibility Index (1-5, 1=Blocked, 5=Open): ", 1, 5)
    days_since_drop = get_valid_int("Enter Days Since Last Supply Drop: ", 0, 365)

    new_zone = {
        "zone_id": zone_id,
        "zone_name": zone_name,
        "severity": str(severity),
        "vulnerability": str(vulnerability),
        "population": str(population),
        "accessibility": str(accessibility),
        "days_since_drop": str(days_since_drop)
    }
    zones.append(new_zone)
    save_csv(ZONES_FILE, ZONES_FIELDS, zones)
    print(f"[Success] Zone '{zone_name}' registered successfully with ID {zone_id}.")


def view_inventory(inventory):
    """Displays all items currently in inventory."""
    print(f"\nCurrent Inventory ({len(inventory)}):")
    if not inventory:
        print("  [!] Inventory is empty.")
        return
    for item in inventory:
        print(f" • [{item['item_id']}] {item['item_name']} | Available: {item['available_qty']} {item['unit']} | Req/1000: {item['required_per_1000']}")


def add_or_update_inventory(inventory):
    print("\n--- Add / Restock Inventory Item ---")
    view_inventory(inventory)

    item_name = get_valid_str("\nEnter Item Name: ")
    add_qty = get_valid_int("Enter Quantity to Add: ", 1, 10000000)

    matched_item = None
    for item in inventory:
        if item["item_name"].strip().lower() == item_name.lower():
            matched_item = item
            break

    if matched_item is not None:
        current_qty = int(float(matched_item["available_qty"]))
        updated_qty = current_qty + add_qty
        matched_item["available_qty"] = str(updated_qty)

        update_req = get_valid_str("Update requirement per 1000 people? (y/n): ").lower()
        if update_req == "y":
            req_per_k = get_valid_int("Enter New Required Quantity per 1000 Population: ", 1, 100000)
            matched_item["required_per_1000"] = str(req_per_k)

        save_csv(INVENTORY_FILE, INVENTORY_FIELDS, inventory)
        print(f"[Success] Updated '{matched_item['item_name']}' ({matched_item['item_id']}): {current_qty} -> {updated_qty} {matched_item['unit']}.")
    else:
        item_id = f"I{101 + len(inventory)}"
        unit = get_valid_str("Enter Unit (e.g., pack, kit, box, unit): ")
        req_per_k = get_valid_int("Enter Required Quantity per 1000 Population: ", 1, 100000)

        new_item = {
            "item_id": item_id,
            "item_name": item_name,
            "unit": unit,
            "available_qty": str(add_qty),
            "required_per_1000": str(req_per_k)
        }
        inventory.append(new_item)
        save_csv(INVENTORY_FILE, INVENTORY_FIELDS, inventory)
        print(f"[Success] Added new item '{item_name}' ({item_id}) with {add_qty} {unit}.")


def main():
    zones = load_csv(ZONES_FILE)
    inventory = load_csv(INVENTORY_FILE)

    while True:
        print("\n=======================================")
        print(" DISASTER RELIEF SUPPLY CHAIN ALLOCATOR ")
        print("========================================")
        print("1. View All Registered Disaster Zones")
        print("2. Register New Disaster Zone")
        print("3. View Inventory")
        print("4. Add / Restock Inventory Item")
        print("5. Execute Supply Allocation Engine")
        print("6. Generate Pandas Analytics Report")
        print("7. View Allocation Charts (Matplotlib)")
        print("8. Exit")

        choice = get_valid_int("\nSelect an option (1-8): ", 1, 8)

        if choice == 1:
            print(f"\nRegistered Disaster Zones ({len(zones)}):")
            for z in zones:
                score = calculate_urgency_score(z)
                print(f" • [{z['zone_id']}] {z['zone_name']} | Severity: {z['severity']}/10 | Pop: {z['population']} | Urgency Score: {score}")

        elif choice == 2:
            register_new_zone(zones)

        elif choice == 3:
            view_inventory(inventory)

        elif choice == 4:
            add_or_update_inventory(inventory)

        elif choice == 5:
            print("\nCalculating Urgency Scores & Allocating Inventory...")
            allocations = run_allocation_engine(zones, inventory)

            dispatches = []
            print("\n--- GENERATED DISPATCH SCHEDULE ---")
            for idx, a in enumerate(allocations):
                dispatch_time, eta = calculate_eta(a["accessibility"])
                disp_id = f"D{1001 + idx}"
                print(f"ID: {disp_id} | Zone: {a['zone_name']:<15} | Item: {a['item_name']:<18} | Allocated: {a['allocated_qty']:<5} | ETA: {eta}")

                dispatches.append({
                    "dispatch_id": disp_id,
                    "zone_id": a["zone_id"],
                    "item_id": a["item_id"],
                    "allocated_qty": a["allocated_qty"],
                    "dispatch_time": dispatch_time,
                    "eta_time": eta
                })

            save_csv(DISPATCHES_FILE, DISPATCH_FIELDS, dispatches)
            print(f"\n[Success] Generated {len(dispatches)} dispatch logs saved to dispatches.csv.")

        elif choice == 6:
            generate_pandas_report(zones)

        elif choice == 7:
            allocations = run_allocation_engine(zones, inventory)
            render_matplotlib_charts(allocations)

        elif choice == 8:
            print("\nShutting down Disaster Relief System. Goodbye!")
            break


if __name__ == "__main__":
    main()