import csv
import random

REQUIRED_COLUMNS = [
    "name",
    "lat",
    "lng",
    "population",
    "severity_index",
    "growth_rate",
    "vulnerable_pct",
    "road_risk",
    "weather_risk",
    "current_cases"
]

def generate_csv(filename, count):
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(REQUIRED_COLUMNS)
        for i in range(count):
            writer.writerow([
                f"Village_{i}",
                round(random.uniform(17.0, 23.0), 6),
                round(random.uniform(77.0, 81.0), 6),
                random.randint(500, 5000),
                round(random.uniform(0.1, 1.0), 2),
                round(random.uniform(1.0, 5.0), 2),
                round(random.uniform(5.0, 40.0), 2),
                round(random.uniform(0.1, 1.0), 2),
                round(random.uniform(0.1, 1.0), 2),
                random.randint(0, 50)
            ])

generate_csv('test_10.csv', 10)
generate_csv('test_100.csv', 100)
generate_csv('test_500.csv', 500)
print("Generated test CSV files.")
