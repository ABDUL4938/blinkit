
from generate_data import build_dataset

data = build_dataset()

# TASK 1: DAY-PART CLASSIFICATION

def day_part(hour):
    if 6 <= hour <= 10:
        return "Morning"
    elif 11 <= hour <= 15:
        return "Afternoon"
    elif 16 <= hour <= 20:
        return "Evening"
    elif 21 <= hour <= 23:
        return "Late night"

# Test boundary hours

print("\nDay-Part Boundary Checks:")

for hour in [6, 10, 11, 15, 16, 20, 21, 23]:
    print(hour, "->", day_part(hour))

# Check mismatches with dataset

mismatches = 0

for order in data["orders"]:
    calculated = day_part(order["order_hour"])

    if calculated != order["day_part"]:
        mismatches += 1

print("\nDay-Part Mismatches:", mismatches)

# TASK 2: LOOKUP DICTIONARIES AND ACTIVE STORES

# Create cluster lookup
cluster_lookup = {}

for cluster in data["clusters"]:
    cluster_lookup[cluster["cluster_id"]] = (
        cluster["cluster_name"],
        cluster["city"]
    )

# Create store lookup
store_lookup = {}

for store in data["dark_stores"]:
    cluster_name, city = cluster_lookup[store["cluster_id"]]

    store_lookup[store["store_id"]] = (
        store["store_name"],
        cluster_name,
        city
    )

# Create category lookup
category_lookup = {}

for category in data["categories"]:
    category_lookup[category["category_id"]] = category["category_name"]

# Find stores appearing in orders
active_store_ids = set()

for order in data["orders"]:
    active_store_ids.add(order["store_id"])

# Print stores with no orders
print("\nStores with No Orders:")

for store_id, details in store_lookup.items():
    if store_id not in active_store_ids:
        print(store_id, details)

print("\nTotal Orders:", len(data["orders"]))

# TASK 3: SEGMENT STATISTICS

def segment_stats(rows):
    n = len(rows)

    compliant = 0
    total_delivery = 0
    frequencies = {}

    for order in rows:
        delivery = order["delivery_minutes"]

        if delivery <= 10:
            compliant += 1

        total_delivery += delivery

        if delivery not in frequencies:
            frequencies[delivery] = 0

        frequencies[delivery] += 1

    compliance_pct = (compliant / n) * 100
    mean_delivery = total_delivery / n

    # Population standard deviation
    squared_deviations = 0

    for order in rows:
        delivery = order["delivery_minutes"]
        squared_deviations += (delivery - mean_delivery) ** 2

    std_dev = (squared_deviations / n) ** 0.5

    # Mode: smallest value wins if tied
    highest_frequency = max(frequencies.values())

    mode = min(
        delivery
        for delivery, frequency in frequencies.items()
        if frequency == highest_frequency
    )

    return (n, compliance_pct, mean_delivery, std_dev, mode)


# Calculate statistics for all orders
print("\nOverall Order Statistics:")
print(segment_stats(data["orders"]))

# Check compliance disagreements
disagreements = 0

for order in data["orders"]:
    calculated = order["delivery_minutes"] <= 10

    if calculated != order["within_10_min"]:
        disagreements += 1

print("\nCompliance Disagreements:", disagreements)

# TASK 4: GROUP ORDERS BY SEGMENTS

# Group by hour
hour_groups = {}

for order in data["orders"]:
    hour = order["order_hour"]

    if hour not in hour_groups:
        hour_groups[hour] = []

    hour_groups[hour].append(order)


# Group by cluster
cluster_groups = {}

for order in data["orders"]:
    store_id = order["store_id"]
    cluster_name = store_lookup[store_id][1]

    if cluster_name not in cluster_groups:
        cluster_groups[cluster_name] = []

    cluster_groups[cluster_name].append(order)


# Group by category
category_groups = {}

for order in data["orders"]:
    category_id = order["category_id"]
    category_name = category_lookup[category_id]

    if category_name not in category_groups:
        category_groups[category_name] = []

    category_groups[category_name].append(order)


# Group by day part
day_part_groups = {}

for order in data["orders"]:
    part = day_part(order["order_hour"])

    if part not in day_part_groups:
        day_part_groups[part] = []

    day_part_groups[part].append(order)


# Function to print a statistics table
def print_segment_table(title, groups):
    print("\n" + title)
    print("-" * 85)

    print("{:<25} {:>8} {:>12} {:>12} {:>12} {:>10}".format(
        "Segment", "Orders", "Compliance", "Mean", "Std Dev", "Mode"
    ))

    for segment, rows in sorted(groups.items()):
        n, compliance, mean, std_dev, mode = segment_stats(rows)

        print("{:<25} {:>8} {:>11.1f}% {:>12.2f} {:>12.2f} {:>10}".format(
            str(segment), n, compliance, mean, std_dev, mode
        ))


# Print all four tables
print_segment_table("HOURLY STATISTICS", hour_groups)
print_segment_table("CLUSTER STATISTICS", cluster_groups)
print_segment_table("CATEGORY STATISTICS", category_groups)
print_segment_table("DAY-PART STATISTICS", day_part_groups)


# Find lowest and highest compliance hours with at least 100 orders
qualifying_hours = []

for hour, rows in hour_groups.items():
    if len(rows) >= 100:
        stats = segment_stats(rows)
        qualifying_hours.append((hour, stats[1]))

lowest_hour = min(qualifying_hours, key=lambda x: x[1])
highest_hour = max(qualifying_hours, key=lambda x: x[1])

print("\nLowest Compliance Hour (100+ orders):", lowest_hour)
print("Highest Compliance Hour (100+ orders):", highest_hour)

# TASK 5: CLUSTER + DAY-PART BOTTLENECK ANALYSIS

cell_groups = {}

for order in data["orders"]:
    store_id = order["store_id"]
    cluster_name = store_lookup[store_id][1]
    part = day_part(order["order_hour"])

    cell = (cluster_name, part)

    if cell not in cell_groups:
        cell_groups[cell] = []

    cell_groups[cell].append(order)


# Print all 32 combinations
print("\nCLUSTER + DAY-PART STATISTICS")
print("-" * 110)

print("{:<30} {:<15} {:>8} {:>12} {:>12} {:>12} {:>10}".format(
    "Cluster", "Day Part", "Orders", "Compliance", "Mean", "Std Dev", "Mode"
))

for cell, rows in sorted(cell_groups.items()):
    n, compliance, mean, std_dev, mode = segment_stats(rows)

    print("{:<30} {:<15} {:>8} {:>11.1f}% {:>12.2f} {:>12.2f} {:>10}".format(
        cell[0], cell[1], n, compliance, mean, std_dev, mode
    ))


# Separate qualifying and non-qualifying cells
qualifying_cells = []
nonqualifying_cells = []

for cell, rows in cell_groups.items():
    stats = segment_stats(rows)

    if stats[0] >= 100:
        qualifying_cells.append((cell, rows, stats))
    else:
        nonqualifying_cells.append((cell, rows, stats))


print("\nQualifying Cell Count:", len(qualifying_cells))


# Find three qualifying cells with lowest compliance
lowest_three = sorted(
    qualifying_cells,
    key=lambda item: item[2][1]
)[:3]


print("\nTOP 3 BOTTLENECK CELLS")

for rank, (cell, rows, stats) in enumerate(lowest_three, start=1):
    late_orders = 0

    for order in rows:
        if order["delivery_minutes"] > 10:
            late_orders += 1

    print(
        "Rank:", rank,
        "| Cell:", cell,
        "| Orders:", stats[0],
        "| Compliance:", round(stats[1], 1),
        "| Late Orders:", late_orders
    )


# Find lowest-compliance non-qualifying cell
if nonqualifying_cells:
    worst_nonqualifying = min(
        nonqualifying_cells,
        key=lambda item: item[2][1]
    )

    print("\nLOWEST-COMPLIANCE NON-QUALIFYING CELL:")
    print("Cell:", worst_nonqualifying[0])
    print("Orders:", worst_nonqualifying[2][0])
    print("Compliance:", round(worst_nonqualifying[2][1], 1))

# TASK 6: BOTTLENECK ROOT-CAUSE ANALYSIS

# Calculate overall average picking and riding times
overall_pick_mean = sum(
    order["pick_minutes"] for order in data["orders"]
) / len(data["orders"])

overall_ride_mean = sum(
    order["ride_minutes"] for order in data["orders"]
) / len(data["orders"])

print("\nOVERALL PICKING MEAN:", round(overall_pick_mean, 2))
print("OVERALL RIDING MEAN:", round(overall_ride_mean, 2))


# Analyse each of the three bottleneck cells
for rank, (cell, rows, stats) in enumerate(lowest_three, start=1):

    cell_pick_mean = sum(
        order["pick_minutes"] for order in rows
    ) / len(rows)

    cell_ride_mean = sum(
        order["ride_minutes"] for order in rows
    ) / len(rows)

    pick_excess = cell_pick_mean - overall_pick_mean
    ride_excess = cell_ride_mean - overall_ride_mean

    if pick_excess >= 0.5 and pick_excess > ride_excess:
        slow_stage = "picking"
    elif ride_excess >= 0.5 and ride_excess > pick_excess:
        slow_stage = "riding"
    else:
        slow_stage = "neither"

    print("\nBOTTLENECK RANK:", rank)
    print("CELL:", cell)
    print("Picking Mean:", round(cell_pick_mean, 2))
    print("Riding Mean:", round(cell_ride_mean, 2))
    print("Picking Excess:", round(pick_excess, 2))
    print("Riding Excess:", round(ride_excess, 2))
    print("Slow Stage:", slow_stage)

    # Check category performance within this cell
    cell_compliance = stats[1]
    category_driven = False

    print("\nCATEGORY ANALYSIS:")

    for category_id, category_name in category_lookup.items():

        category_rows = [
            order for order in rows
            if order["category_id"] == category_id
        ]

        if len(category_rows) >= 20:
            category_stats = segment_stats(category_rows)
            category_compliance = category_stats[1]

            gap = cell_compliance - category_compliance

            print(
                category_name,
                "| Orders:", len(category_rows),
                "| Compliance:", round(category_compliance, 1),
                "| Gap:", round(gap, 1)
            )

            if gap >= 20:
                category_driven = True

                category_pick_mean = sum(
                    order["pick_minutes"] for order in category_rows
                ) / len(category_rows)

                other_rows = [
                    order for order in rows
                    if order["category_id"] != category_id
                ]

                other_pick_mean = sum(
                    order["pick_minutes"] for order in other_rows
                ) / len(other_rows)

                print("CATEGORY-DRIVEN:", category_name)
                print("Category Picking Mean:", round(category_pick_mean, 2))
                print("Other Categories Picking Mean:", round(other_pick_mean, 2))

    print("Category-Driven Cell:", category_driven)
# TASK 7: WEEKLY PERFORMANCE COMPARISON BY CITY
print("\nAVAILABLE ORDER KEYS:")
print(list(data["orders"][0].keys()))
bottleneck_cells = {
    ("Andheri-Bandra West", "Evening"),
    ("Whitefield-Marathahalli", "Morning"),
    ("Koramangala-HSR", "Afternoon")
}


# Group orders by city
city_groups = {}

for order in data["orders"]:
    store_id = order["store_id"]
    city = store_lookup[store_id][2]

    if city not in city_groups:
        city_groups[city] = []

    city_groups[city].append(order)


print("\nWEEKLY PERFORMANCE BY CITY")
print("=" * 100)


for city, rows in sorted(city_groups.items()):

    early_all = []
    late_all = []
    early_outside = []
    late_outside = []

    for order in rows:

        store_id = order["store_id"]
        cluster_name = store_lookup[store_id][1]
        part = day_part(order["order_hour"])

        cell = (cluster_name, part)

        if order["order_week"] in [1, 2]:
            early_all.append(order)

            if cell not in bottleneck_cells:
                early_outside.append(order)

        elif order["order_week"] in [7, 8]:
            late_all.append(order)

            if cell not in bottleneck_cells:
                late_outside.append(order)

    early_all_stats = segment_stats(early_all)
    late_all_stats = segment_stats(late_all)

    early_outside_stats = segment_stats(early_outside)
    late_outside_stats = segment_stats(late_outside)

    all_fall = early_all_stats[1] - late_all_stats[1]
    outside_fall = early_outside_stats[1] - late_outside_stats[1]

    print("\nCITY:", city)

    print("ALL ORDERS")
    print("Weeks 1-2 | Orders:", early_all_stats[0],
          "| Compliance:", round(early_all_stats[1], 1), "%")
    print("Weeks 7-8 | Orders:", late_all_stats[0],
          "| Compliance:", round(late_all_stats[1], 1), "%")
    print("Compliance Fall:", round(all_fall, 1), "percentage points")

    print("OUTSIDE TOP 3 BOTTLENECKS")
    print("Weeks 1-2 | Orders:", early_outside_stats[0],
          "| Compliance:", round(early_outside_stats[1], 1), "%")
    print("Weeks 7-8 | Orders:", late_outside_stats[0],
          "| Compliance:", round(late_outside_stats[1], 1), "%")
    print("Compliance Fall:", round(outside_fall, 1), "percentage points")
