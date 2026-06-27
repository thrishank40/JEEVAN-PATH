import networkx as nx
import os
import numpy as np
import math
from dotenv import load_dotenv
load_dotenv()
from core.priority_engine import calculate_priority_score, is_emergency_override


# ================================
# BUILD GRAPH
# ================================
import requests

def build_graph(villages):
    G = nx.Graph()

    api_key = os.getenv("GOOGLE_MAPS_API_KEY")

    for v in villages:
        G.add_node(v['id'])

    if not api_key or len(villages) > 10:
        print(f"Notice: {len(villages)} villages exceeds Google API limits (or no key) - using fallback haversine.")
        return fallback_graph(villages)

    try:
        locations = "|".join(
            [f"{v['lat']},{v['lng']}" for v in villages]
        )

        url = (
            "https://maps.googleapis.com/maps/api/distancematrix/json"
            f"?origins={locations}&destinations={locations}"
            f"&mode=driving&key={api_key}"
        )

        response = requests.get(url).json()

        if response.get("status") != "OK":
            print("Notice: Distance Matrix failed - using fallback.")
            return fallback_graph(villages)

        rows = response["rows"]

        for i in range(len(villages)):
            for j in range(len(villages)):
                if i == j:
                    continue

                element = rows[i]["elements"][j]

                if element["status"] == "OK":
                    road_distance = element["distance"]["value"] / 1000.0
                else:
                    road_distance = haversine_distance(
                        villages[i]['lat'], villages[i]['lng'],
                        villages[j]['lat'], villages[j]['lng']
                    )

                risk_factor = 1 + (
                    villages[i].get('road_risk', 0) +
                    villages[i].get('weather_risk', 0) +
                    villages[j].get('road_risk', 0) +
                    villages[j].get('weather_risk', 0)
                ) / 4

                weight = road_distance * risk_factor

                G.add_edge(
                    villages[i]['id'],
                    villages[j]['id'],
                    weight=weight,
                    distance=road_distance
                )

        print("Success: Road-based graph built successfully.")
        return G

    except Exception as e:
        print("Distance Matrix Error:", e)
        return fallback_graph(villages)


def fallback_graph(villages):
    G = nx.Graph()
    for v in villages:
        G.add_node(v['id'])

    for i in range(len(villages)):
        for j in range(i + 1, len(villages)):
            dist = haversine_distance(
                villages[i]['lat'], villages[i]['lng'],
                villages[j]['lat'], villages[j]['lng']
            )

            G.add_edge(
                villages[i]['id'],
                villages[j]['id'],
                weight=dist,
                distance=dist
            )
    return G

# ================================
# HAVERSINE
# ================================
def haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371.0
    dLat = math.radians(lat2 - lat1)
    dLon = math.radians(lon2 - lon1)
    a = math.sin(dLat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dLon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


# ================================
# OPTIMIZATION (Dijkstra Based)
# ================================
def optimize_routes(villages, num_clinics=2):

    if not villages:
        return [], {}

    G = build_graph(villages)

    for v in villages:
        priority = calculate_priority_score(v, 1.0)
        v['priority'] = priority
        v['emergency'] = is_emergency_override(v)

    sorted_villages = sorted(
        villages,
        key=lambda x: (x['emergency'], x['priority']),
        reverse=True
    )

    clinics = {i: [] for i in range(1, num_clinics + 1)}

    for index, v in enumerate(sorted_villages):
        clinic_idx = (index % num_clinics) + 1
        clinics[clinic_idx].append(v)

    routes = {}
    total_opt_dist = 0
    total_naive_dist = 0

    for c_id, alloc_villages in clinics.items():
        if not alloc_villages:
            continue

        current_node = alloc_villages[0]['id']
        route = [current_node]
        unvisited = [v['id'] for v in alloc_villages if v['id'] != current_node]

        while unvisited:
            shortest_dist = float('inf')
            next_node = None
            
            for u in unvisited:
                if G.has_edge(current_node, u):
                    w = G[current_node][u].get('weight', float('inf'))
                    if w < shortest_dist:
                        shortest_dist = w
                        next_node = u

            if next_node:
                total_opt_dist += shortest_dist
                route.append(next_node)
                unvisited.remove(next_node)
                current_node = next_node
            else:
                break

        for i in range(len(alloc_villages) - 1):
            total_naive_dist += G.edges[
                alloc_villages[i]['id'],
                alloc_villages[i + 1]['id']
            ].get('distance', 10)

        routes[c_id] = route

    km_saved = max(0, total_naive_dist - total_opt_dist)

    coverage_improvement = (
        min(100, (km_saved / total_naive_dist) * 100)
        if total_naive_dist else 0
    )

    cost_savings = km_saved * 12
    haei = (coverage_improvement * 40 * 80) / 10000

    sim_metrics = {
        'km_saved': float(np.round(km_saved, 2)),
        'coverage_improvement': float(np.round(coverage_improvement, 2)),
        'avg_response_time_reduction': float(np.round(km_saved / 40, 2)),
        'cost_savings_inr': float(np.round(cost_savings, 2)),
        'haei': float(np.round(haei, 2))
    }

    full_routes = []

    for c_id, node_ids in routes.items():
        clinic_route = []

        for order, nid in enumerate(node_ids, start=1):
            v_data = next(v for v in villages if v['id'] == nid)

            clinic_route.append({
                'order': order,  # 🔥 ADDED ROUTE NUMBER
                'id': v_data['id'],
                'name': v_data['name'],
                'lat': v_data['lat'],
                'lng': v_data['lng'],
                'priority': v_data['priority'],
                'emergency': v_data['emergency']
            })

        full_routes.append({
            'clinic_id': c_id,
            'path': clinic_route
        })

    return full_routes, sim_metrics