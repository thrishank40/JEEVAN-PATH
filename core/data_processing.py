import pandas as pd
import sqlite3
from core.models import get_connection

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

def process_and_store_csv(filepath):
    try:
        try:
            df = pd.read_csv(filepath)
        except UnicodeDecodeError:
            return False, "CSV encoding issue: Please ensure the file is saved with UTF-8 encoding."
        except pd.errors.EmptyDataError:
            return False, "Pandas parsing failure: The uploaded CSV file is empty."
        except pd.errors.ParserError:
            return False, "Pandas parsing failure: The CSV file is malformed."

        df.columns = df.columns.str.strip().str.lower()

        missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
        if missing:
            return False, f"Missing column(s): {', '.join(missing)}"

        df = df[REQUIRED_COLUMNS]

        numeric_cols = REQUIRED_COLUMNS[1:]
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        original_len = len(df)
        df = df.dropna()

        if df.empty:
            if original_len > 0:
                return False, "Invalid data: All rows contained invalid or missing numeric values."
            return False, "CSV contains invalid or empty data."
            
        invalid_lats = df[(df['lat'] < -90) | (df['lat'] > 90)]
        if not invalid_lats.empty:
            return False, f"Invalid latitude: Found values outside -90 to 90 range (e.g., {invalid_lats.iloc[0]['lat']})."

        invalid_lngs = df[(df['lng'] < -180) | (df['lng'] > 180)]
        if not invalid_lngs.empty:
            return False, f"Invalid longitude: Found values outside -180 to 180 range (e.g., {invalid_lngs.iloc[0]['lng']})."

        try:
            conn = get_connection()
            cursor = conn.cursor()
        except sqlite3.Error:
            return False, "Database unavailable: Could not connect to the database."

        try:
            cursor.execute("DELETE FROM villages")

            for _, row in df.iterrows():
                cursor.execute("""
                    INSERT INTO villages 
                    (name, lat, lng, population, severity_index, growth_rate, vulnerable_pct, road_risk, weather_risk, current_cases)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    row["name"],
                    float(row["lat"]),
                    float(row["lng"]),
                    int(row["population"]),
                    float(row["severity_index"]),
                    float(row["growth_rate"]),
                    float(row["vulnerable_pct"]),
                    float(row["road_risk"]),
                    float(row["weather_risk"]),
                    int(row["current_cases"])
                ))

            conn.commit()
            conn.close()
        except sqlite3.Error as e:
            conn.rollback()
            conn.close()
            return False, f"Database insertion failure: {str(e)}"

        return True, f"{len(df)} villages successfully loaded."

    except Exception as e:
        return False, f"Unhandled exception during CSV processing: {str(e)}"


def get_all_villages():
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM villages")
        villages = [dict(row) for row in cursor.fetchall()]

        conn.close()
        return villages

    except Exception as e:
        print("Database Fetch Error:", e)
        return []