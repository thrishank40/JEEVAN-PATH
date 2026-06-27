import numpy as np

def calculate_priority_score(village, adjusted_travel_time):
    """
    Computes dynamic healthcare priority.
    Formula: Priority Score = (Severity × Population × Growth Rate × Vulnerable %) / Adjusted Travel Time.
    Includes fairness penalty factor based on last_visited to prevent bias.
    """
    severity = max(0.1, village.get('severity_index', 0.1)) # Prevent 0 division/multiplication
    population = max(1, village.get('population', 1))
    growth_rate = max(0.1, village.get('growth_rate', 0.1))
    vulnerable_pct = max(0.1, village.get('vulnerable_pct', 0.1))
    
    # Adjusted travel time should not be zero
    safe_travel_time = max(1.0, adjusted_travel_time)
    
    # Base priority
    priority = (severity * population * growth_rate * vulnerable_pct) / safe_travel_time
    
    # Fairness Penalty / Boost (Simulation context: mock logic for last_visited)
    # If not visited, artificially inflate priority by a fairness multiplier
    fairness_multiplier = 1.0
    if not village.get('last_visited'):
        fairness_multiplier = 1.5 # 50% boost if never visited
    
    adjusted_priority = priority * fairness_multiplier
    
    # Ensure numerical stability using numpy
    if np.isnan(adjusted_priority) or np.isinf(adjusted_priority):
        return 0.0
        
    return float(np.round(adjusted_priority, 4))

def calculate_future_risk(current_cases, growth_factor):
    """
    Predictive Trend Adjustment: Future Risk = Current Cases × Growth Factor
    """
    return int(current_cases * (1 + growth_factor))

def calculate_haei(coverage_pct, average_speed, equity_score):
    """
    Health Access Efficiency Index (HAEI) = Coverage x Speed x Equity
    Values normalized to 0-100 scale.
    """
    return float(np.round((coverage_pct * average_speed * equity_score) / 10000, 2))

def is_emergency_override(village, severity_threshold=8.0):
    """Checks if a village requires immediate rerouting due to critical severity"""
    return village.get('severity_index', 0) >= severity_threshold
