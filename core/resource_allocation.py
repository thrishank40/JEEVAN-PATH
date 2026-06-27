from core.priority_engine import calculate_priority_score


def allocate_resources(villages, budget_docs=5, budget_kits=200, budget_vaccines=500):
    """
    Distributes limited doctors, medical kits, and vaccines per clinic/village
    while minimizing shortage based on Priority Score.
    """
    # Ensure every village has a priority score (defensive fallback)
    for v in villages:
        if 'priority' not in v:
            v['priority'] = calculate_priority_score(v, 1.0)

    # Sort by priority
    sorted_v = sorted(villages, key=lambda x: x.get('priority', 0), reverse=True)
    
    allocations = []
    rem_docs = budget_docs
    rem_kits = budget_kits
    rem_vaccs = budget_vaccines
    
    for v in sorted_v:
        # Base needs derived from population and severity
        needs_kits = min(rem_kits, int((v['population'] * v['severity_index']) * 0.05))
        needs_vaccs = min(rem_vaccs, int(v['population'] * v['vulnerable_pct']))
        
        # Doctor allocation - max 2 per village
        docs = 0
        if rem_docs > 0 and v['priority'] > 100:
            docs = min(2, rem_docs)
            
        allocations.append({
            'village_id': v['id'],
            'village_name': v['name'],
            'doctors': docs,
            'kits': needs_kits,
            'vaccines': needs_vaccs
        })
        
        rem_docs -= docs
        rem_kits -= needs_kits
        rem_vaccs -= needs_vaccs
        
        if rem_docs == 0 and rem_kits == 0 and rem_vaccs == 0:
            break
            
    return allocations
