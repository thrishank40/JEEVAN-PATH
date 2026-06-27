/* ═══════════════════════════════════════════════════════
   JEEVANPATH — Main Application JavaScript
   ═══════════════════════════════════════════════════════ */

// ── Global State ──────────────────────────────────────
let map = null;
let mapEngine = null; // 'google' or 'leaflet'
let markers = [];
let routeLayers = [];
let villageData = [];
let lastOptimizationData = null;
window._mapInitialized = false;

// ── Toast Notifications ───────────────────────────────
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = 'toast toast-' + type;
    const icons = { success: '✓', error: '✕', info: 'ℹ' };
    toast.innerHTML = '<span>' + (icons[type] || '') + '</span> ' + escapeHtml(message);
    container.appendChild(toast);
    toast.addEventListener('click', function() { removeToast(toast); });
    setTimeout(function() { removeToast(toast); }, 4000);
}

function removeToast(toast) {
    toast.style.animation = 'toastSlideOut 0.3s ease forwards';
    setTimeout(function() { toast.remove(); }, 300);
}

function escapeHtml(text) {
    var div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ── Sidebar Navigation ───────────────────────────────
function switchPanel(panelName, element) {
    document.querySelectorAll('.panel').forEach(function(p) { p.classList.remove('active'); });
    document.querySelectorAll('.nav-item').forEach(function(n) { n.classList.remove('active'); });

    var panel = document.getElementById('panel-' + panelName);
    if (panel) panel.classList.add('active');
    if (element) element.classList.add('active');

    // Resize map when switching to optimization panel
    if (panelName === 'optimization' && map) {
        setTimeout(function() {
            if (mapEngine === 'google') {
                google.maps.event.trigger(map, 'resize');
            } else if (mapEngine === 'leaflet') {
                map.invalidateSize();
            }
        }, 300);
    }

    // Load data for panels that need it
    if (panelName === 'explorer') loadVillages();
    if (panelName === 'activity') loadActivity();

    // Close mobile sidebar
    if (window.innerWidth < 768) {
        closeSidebar();
    }

    // Re-init lucide icons for new panel content
    if (typeof lucide !== 'undefined') lucide.createIcons();
}

function toggleSidebar() {
    var sidebar = document.getElementById('sidebar');
    var overlay = document.getElementById('sidebarOverlay');
    sidebar.classList.toggle('open');
    overlay.classList.toggle('active');
}

function closeSidebar() {
    var sidebar = document.getElementById('sidebar');
    var overlay = document.getElementById('sidebarOverlay');
    sidebar.classList.remove('open');
    overlay.classList.remove('active');
}

// ── File Upload ───────────────────────────────────────
function handleFileUpload(event) {
    var file = event.target.files[0];
    if (!file) return;

    if (file.size > 5 * 1024 * 1024) {
        showToast('File too large. Maximum 5MB.', 'error');
        return;
    }

    var formData = new FormData();
    formData.append('file', file);

    var statusDiv = document.getElementById('uploadStatus');
    statusDiv.innerHTML = '<span style="color:var(--primary-blue)"><span class="spinner"></span> Processing CSV via Pandas Engine...</span>';

    fetch('/api/upload_csv', {
        method: 'POST',
        body: formData
    })
    .then(function(response) { return response.json(); })
    .then(function(data) {
        if (data.success) {
            statusDiv.innerHTML = '<span style="color:var(--success)">✓ ' + escapeHtml(data.message) + '</span>';
            showToast(data.message, 'success');
            setTimeout(function() {
                document.querySelectorAll('.nav-item')[1].click();
            }, 1500);
        } else {
            statusDiv.innerHTML = '<span style="color:var(--danger)">✕ ' + escapeHtml(data.message) + '</span>';
            showToast(data.message, 'error');
        }
    })
    .catch(function() {
        statusDiv.innerHTML = '<span style="color:var(--danger)">✕ Upload failed. Please try again.</span>';
        showToast('Upload failed', 'error');
    });
}

// Drag-and-drop support
document.addEventListener('DOMContentLoaded', function() {
    var dropZone = document.getElementById('dropZone');
    if (!dropZone) return;

    dropZone.addEventListener('dragover', function(e) {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });
    dropZone.addEventListener('dragleave', function() {
        dropZone.classList.remove('dragover');
    });
    dropZone.addEventListener('drop', function(e) {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        var files = e.dataTransfer.files;
        if (files.length > 0) {
            document.getElementById('fileInput').files = files;
            handleFileUpload({ target: { files: files } });
        }
    });
});

// ── Optimization ──────────────────────────────────────
function runOptimization() {
    var btn = document.getElementById('btnOptimize');
    if (btn.disabled) return;
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Optimizing...';

    document.getElementById('mapLoader').style.display = 'block';

    var clinics = document.getElementById('clinicCount').value;

    fetch('/api/optimize?clinics=' + clinics)
    .then(function(response) { return response.json(); })
    .then(function(data) {
        document.getElementById('mapLoader').style.display = 'none';
        btn.disabled = false;
        btn.innerHTML = '<i data-lucide="play" style="width:14px;height:14px;"></i> Run Optimization';
        if (typeof lucide !== 'undefined') lucide.createIcons();

        if (data.error) {
            showToast(data.error, 'error');
            return;
        }

        lastOptimizationData = data;
        drawRoutesOnMap(data.routes);
        updateSimulationDashboard(data.metrics);
        renderCharts(data.metrics, data.resources, data.routes);
        showToast('Optimization complete!', 'success');

        setTimeout(function() {
            document.querySelectorAll('.nav-item')[2].click();
        }, 2500);
    })
    .catch(function() {
        document.getElementById('mapLoader').style.display = 'none';
        btn.disabled = false;
        btn.innerHTML = '<i data-lucide="play" style="width:14px;height:14px;"></i> Run Optimization';
        if (typeof lucide !== 'undefined') lucide.createIcons();
        showToast('Optimization failed. Please upload data first.', 'error');
    });
}

// ═══════════════════════════════════════════════════════
// MAP ENGINE — Dual Architecture (Google Maps + Leaflet)
// ═══════════════════════════════════════════════════════

function initGoogleMap() {
    if (window._mapInitialized) return;
    try {
        map = new google.maps.Map(document.getElementById("map"), {
            center: { lat: 20.5937, lng: 78.9629 },
            zoom: 5,
            styles: [
                { elementType: 'geometry', stylers: [{ color: '#f5f5f5' }] },
                { elementType: 'labels.text.fill', stylers: [{ color: '#616161' }] },
                { featureType: 'water', elementType: 'geometry', stylers: [{ color: '#c9d6e3' }] },
                { featureType: 'road', elementType: 'geometry', stylers: [{ color: '#ffffff' }] }
            ]
        });
        mapEngine = 'google';
        window._mapInitialized = true;
        showMapEngineBadge('Google Maps');
    } catch (e) {
        console.warn('Google Maps init failed, falling back to Leaflet:', e);
        initLeafletMap();
    }
}

function initLeafletMap() {
    if (window._mapInitialized) return;
    var mapEl = document.getElementById('map');
    if (!mapEl) return;

    map = L.map('map').setView([20.5937, 78.9629], 5);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors',
        maxZoom: 18
    }).addTo(map);

    mapEngine = 'leaflet';
    window._mapInitialized = true;
    showMapEngineBadge('OpenStreetMap');
}

function showMapEngineBadge(engine) {
    var badge = document.getElementById('mapEngineBadge');
    if (badge) {
        badge.textContent = '🗺 ' + engine;
        badge.style.display = 'block';
    }
}

// ── Map Drawing ───────────────────────────────────────
function clearMap() {
    if (mapEngine === 'google') {
        markers.forEach(function(m) { m.setMap(null); });
        routeLayers.forEach(function(r) {
            if (r.setMap) r.setMap(null);
            if (r.setDirections) r.setDirections({ routes: [] });
        });
    } else if (mapEngine === 'leaflet') {
        markers.forEach(function(m) { map.removeLayer(m); });
        routeLayers.forEach(function(r) { map.removeLayer(r); });
    }
    markers = [];
    routeLayers = [];
}

var routeColors = ['#ef4444', '#4a90d9', '#10b981', '#f59e0b', '#8b5cf6'];

function drawRoutesOnMap(routes) {
    if (!map) return;
    clearMap();

    var allPoints = [];

    routes.forEach(function(route, index) {
        var color = routeColors[index % routeColors.length];

        if (route.path.length < 1) return;

        // Add markers
        route.path.forEach(function(p) {
            addMarker(p, color, route.clinic_id);
            allPoints.push([p.lat, p.lng]);
        });

        // Draw route lines
        if (route.path.length >= 2) {
            if (mapEngine === 'google') {
                drawGoogleRoute(route, color);
            } else if (mapEngine === 'leaflet') {
                drawLeafletRoute(route, color);
            }
        }
    });

    // Fit bounds to show all markers
    fitMapBounds(allPoints);
}

function addMarker(point, color, clinicId) {
    var popupContent = '<div style="font-family:Inter,sans-serif;font-size:13px;line-height:1.5;">' +
        '<strong>' + escapeHtml(point.name) + '</strong><br>' +
        'Clinic: ' + clinicId + ' | Order: #' + point.order + '<br>' +
        'Priority: ' + (point.priority ? point.priority.toFixed(1) : 'N/A') + '<br>' +
        (point.emergency ? '<span style="color:#ef4444;font-weight:600;">⚠ Emergency</span>' : '✓ Normal') +
        '</div>';

    if (mapEngine === 'google') {
        var marker = new google.maps.Marker({
            position: { lat: point.lat, lng: point.lng },
            map: map,
            label: {
                text: point.order.toString(),
                color: 'white',
                fontWeight: 'bold',
                fontSize: '11px'
            },
            icon: {
                path: google.maps.SymbolPath.CIRCLE,
                fillColor: color,
                fillOpacity: 1,
                strokeColor: '#fff',
                strokeWeight: 2,
                scale: 14
            },
            title: point.name
        });
        var infoWindow = new google.maps.InfoWindow({ content: popupContent });
        marker.addListener('click', function() { infoWindow.open(map, marker); });
        markers.push(marker);
    } else if (mapEngine === 'leaflet') {
        var circleMarker = L.circleMarker([point.lat, point.lng], {
            radius: 14,
            fillColor: color,
            color: '#fff',
            weight: 2,
            opacity: 1,
            fillOpacity: 0.9
        }).addTo(map);

        // Add number label
        var numberIcon = L.divIcon({
            className: 'leaflet-marker-number',
            html: '<div style="color:white;font-weight:700;font-size:11px;text-align:center;line-height:28px;">' + point.order + '</div>',
            iconSize: [28, 28],
            iconAnchor: [14, 14]
        });
        var labelMarker = L.marker([point.lat, point.lng], { icon: numberIcon, interactive: false }).addTo(map);

        circleMarker.bindPopup(popupContent);
        markers.push(circleMarker);
        markers.push(labelMarker);
    }
}

function drawGoogleRoute(route, color) {
    // Try DirectionsService first, fall back to polyline
    var directionsService = new google.maps.DirectionsService();

    var origin = { lat: route.path[0].lat, lng: route.path[0].lng };
    var destination = { lat: route.path[route.path.length - 1].lat, lng: route.path[route.path.length - 1].lng };
    var waypoints = route.path.slice(1, -1).map(function(p) {
        return { location: { lat: p.lat, lng: p.lng }, stopover: true };
    });

    var renderer = new google.maps.DirectionsRenderer({
        suppressMarkers: true,
        polylineOptions: { strokeColor: color, strokeWeight: 4, strokeOpacity: 0.8 }
    });
    renderer.setMap(map);
    routeLayers.push(renderer);

    directionsService.route({
        origin: origin,
        destination: destination,
        waypoints: waypoints,
        optimizeWaypoints: false,
        travelMode: google.maps.TravelMode.DRIVING
    }, function(result, status) {
        if (status === 'OK') {
            renderer.setDirections(result);
        } else {
            // Fallback: draw straight polyline
            renderer.setMap(null);
            var path = route.path.map(function(p) { return { lat: p.lat, lng: p.lng }; });
            var polyline = new google.maps.Polyline({
                path: path,
                strokeColor: color,
                strokeWeight: 3,
                strokeOpacity: 0.7,
                geodesic: true
            });
            polyline.setMap(map);
            routeLayers.push(polyline);
        }
    });
}

function drawLeafletRoute(route, color) {
    var latlngs = route.path.map(function(p) { return [p.lat, p.lng]; });
    var polyline = L.polyline(latlngs, {
        color: color,
        weight: 4,
        opacity: 0.8,
        dashArray: '8, 4'
    }).addTo(map);
    routeLayers.push(polyline);
}

function fitMapBounds(points) {
    if (points.length === 0) return;

    if (mapEngine === 'google') {
        var bounds = new google.maps.LatLngBounds();
        points.forEach(function(p) { bounds.extend({ lat: p[0], lng: p[1] }); });
        map.fitBounds(bounds, { padding: 50 });
    } else if (mapEngine === 'leaflet') {
        map.fitBounds(points, { padding: [30, 30] });
    }
}

// ═══════════════════════════════════════════════════════
// CHARTS
// ═══════════════════════════════════════════════════════

var travelChartInstance = null;
var fairnessChartInstance = null;
var resourceChartInstance = null;

var chartColors = {
    blue: 'rgba(74, 144, 217, 0.7)',
    blueBg: 'rgba(74, 144, 217, 0.15)',
    pink: 'rgba(247, 163, 200, 0.7)',
    green: 'rgba(16, 185, 129, 0.7)',
    red: 'rgba(239, 68, 68, 0.7)',
    purple: 'rgba(139, 92, 246, 0.7)',
    gray: 'rgba(226, 232, 240, 0.8)'
};

function renderCharts(metrics, resources, routes) {
    if (travelChartInstance) travelChartInstance.destroy();
    if (fairnessChartInstance) fairnessChartInstance.destroy();
    if (resourceChartInstance) resourceChartInstance.destroy();

    var commonOptions = {
        responsive: true,
        maintainAspectRatio: true,
        plugins: {
            legend: { position: 'bottom', labels: { padding: 12, usePointStyle: true, font: { family: 'Inter', size: 11 } } }
        }
    };

    // Travel Reduction Chart
    var ctxTravel = document.getElementById('travelReductionChart').getContext('2d');
    travelChartInstance = new Chart(ctxTravel, {
        type: 'bar',
        data: {
            labels: ['Logistics Distance'],
            datasets: [{
                label: 'Naive Routing (km)',
                data: [metrics.km_saved * 2],
                backgroundColor: chartColors.pink,
                borderRadius: 6
            }, {
                label: 'Optimized (km)',
                data: [metrics.km_saved],
                backgroundColor: chartColors.blue,
                borderRadius: 6
            }]
        },
        options: {
            ...commonOptions,
            scales: { y: { beginAtZero: true, grid: { color: 'rgba(0,0,0,0.04)' } }, x: { grid: { display: false } } }
        }
    });

    // Coverage Distribution Chart — computed from actual data
    var emergencyCount = 0;
    var totalCount = 0;
    if (routes) {
        routes.forEach(function(r) {
            r.path.forEach(function(p) {
                totalCount++;
                if (p.emergency) emergencyCount++;
            });
        });
    }
    var priorityPct = totalCount > 0 ? Math.round((emergencyCount / totalCount) * 100) : 0;
    var routinePct = totalCount > 0 ? 100 - priorityPct : 0;

    var ctxFairness = document.getElementById('fairnessDistChart').getContext('2d');
    fairnessChartInstance = new Chart(ctxFairness, {
        type: 'doughnut',
        data: {
            labels: ['Emergency Priority', 'Routine Coverage'],
            datasets: [{
                data: [priorityPct, routinePct],
                backgroundColor: [chartColors.red, chartColors.blue],
                borderWidth: 0
            }]
        },
        options: { ...commonOptions, cutout: '65%' }
    });

    // Resource Allocation Chart
    if (resources && resources.length > 0) {
        var top5 = resources.slice(0, 5);
        var labels = top5.map(function(r) { return r.village_name; });
        var docs = top5.map(function(r) { return r.doctors; });
        var kits = top5.map(function(r) { return r.kits; });
        var vaccines = top5.map(function(r) { return r.vaccines; });

        var ctxResource = document.getElementById('resourceChart').getContext('2d');
        resourceChartInstance = new Chart(ctxResource, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    { label: 'Doctors', data: docs, backgroundColor: chartColors.red, borderRadius: 4 },
                    { label: 'Kits', data: kits, backgroundColor: chartColors.green, borderRadius: 4 },
                    { label: 'Vaccines', data: vaccines, backgroundColor: chartColors.blue, borderRadius: 4 }
                ]
            },
            options: {
                ...commonOptions,
                scales: {
                    y: { beginAtZero: true, stacked: true, grid: { color: 'rgba(0,0,0,0.04)' } },
                    x: { stacked: true, grid: { display: false } }
                }
            }
        });
    }
}

function updateSimulationDashboard(metrics) {
    var grid = document.getElementById('simMetricsGrid');
    grid.innerHTML =
        '<div class="metric-card"><div class="metric-label">Kilometers Saved</div><div class="metric-value">' + metrics.km_saved + ' km</div></div>' +
        '<div class="metric-card"><div class="metric-label">Coverage Improved</div><div class="metric-value">' + metrics.coverage_improvement + '%</div></div>' +
        '<div class="metric-card"><div class="metric-label">Avg Response Time Drop</div><div class="metric-value">' + metrics.avg_response_time_reduction + ' hrs</div></div>' +
        '<div class="metric-card"><div class="metric-label">Estimated Savings</div><div class="metric-value" style="color:var(--mint-dark);">₹ ' + metrics.cost_savings_inr + '</div></div>';

    document.getElementById('haeiScore').textContent = metrics.haei + '/100';
}

// ═══════════════════════════════════════════════════════
// VILLAGE EXPLORER
// ═══════════════════════════════════════════════════════

function loadVillages() {
    fetch('/api/villages')
    .then(function(res) { return res.json(); })
    .then(function(data) {
        if (data.error) {
            showToast(data.error, 'error');
            return;
        }
        villageData = data;
        renderVillageTable(villageData);
    })
    .catch(function() {
        showToast('Failed to load village data', 'error');
    });
}

function renderVillageTable(villages) {
    var tbody = document.getElementById('villageTableBody');
    if (!villages || villages.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;padding:2rem;color:var(--text-muted);">No villages found. Upload data first.</td></tr>';
        return;
    }

    tbody.innerHTML = villages.map(function(v) {
        var severityClass = v.severity_index >= 0.85 ? 'critical' :
                           v.severity_index >= 0.7 ? 'high' :
                           v.severity_index >= 0.5 ? 'medium' : 'low';
        var statusBadge = v.emergency ?
            '<span class="badge badge-red">Emergency</span>' :
            '<span class="badge badge-green">Normal</span>';

        return '<tr>' +
            '<td><strong>' + escapeHtml(v.name) + '</strong></td>' +
            '<td>' + v.population.toLocaleString() + '</td>' +
            '<td><span class="severity-dot severity-' + severityClass + '"></span>' + v.severity_index.toFixed(2) + '</td>' +
            '<td>' + v.current_cases + '</td>' +
            '<td>' + (v.priority ? v.priority.toFixed(1) : '—') + '</td>' +
            '<td>' + statusBadge + '</td>' +
            '</tr>';
    }).join('');
}

function searchVillages(query) {
    if (!villageData.length) return;
    var q = query.toLowerCase();
    var filtered = villageData.filter(function(v) {
        return v.name.toLowerCase().indexOf(q) !== -1;
    });
    renderVillageTable(filtered);
}

function filterBySeverity(minStr) {
    if (!villageData.length) { loadVillages(); return; }
    if (!minStr) { renderVillageTable(villageData); return; }

    var min = parseFloat(minStr);
    var max = min === 0 ? 0.5 : min === 0.5 ? 0.7 : min === 0.7 ? 0.85 : 10;
    var filtered = villageData.filter(function(v) {
        return v.severity_index >= min && v.severity_index < max;
    });
    renderVillageTable(filtered);
}

function sortVillages(field) {
    if (!villageData.length) { loadVillages(); return; }
    var reverse = field !== 'name';
    villageData.sort(function(a, b) {
        var va = a[field] || 0;
        var vb = b[field] || 0;
        if (typeof va === 'string') return reverse ? vb.localeCompare(va) : va.localeCompare(vb);
        return reverse ? vb - va : va - vb;
    });
    renderVillageTable(villageData);
}

// ═══════════════════════════════════════════════════════
// ACTIVITY LOG
// ═══════════════════════════════════════════════════════

function loadActivity() {
    fetch('/api/activity')
    .then(function(res) { return res.json(); })
    .then(function(data) {
        if (data.error) return;
        renderActivity(data);
    })
    .catch(function() {});
}

function renderActivity(activities) {
    var container = document.getElementById('activityList');
    if (!activities || activities.length === 0) {
        container.innerHTML =
            '<div class="empty-state">' +
            '<h4>No activity yet</h4>' +
            '<p>Actions will appear here as you use the platform</p>' +
            '</div>';
        return;
    }

    var actionIcons = {
        login: { icon: '🔑', cls: 'login' },
        logout: { icon: '🚪', cls: 'logout' },
        upload: { icon: '📁', cls: 'upload' },
        optimize: { icon: '🗺', cls: 'optimize' },
        emergency: { icon: '🚑', cls: 'emergency' },
        export: { icon: '📊', cls: 'export' }
    };

    container.innerHTML = activities.map(function(a) {
        var cfg = actionIcons[a.action] || { icon: '📋', cls: 'login' };
        var timeStr = a.timestamp ? new Date(a.timestamp + 'Z').toLocaleString() : '';
        return '<div class="activity-item">' +
            '<div class="activity-icon ' + cfg.cls + '">' + cfg.icon + '</div>' +
            '<div class="activity-content">' +
            '<div class="activity-action">' + escapeHtml(a.action.charAt(0).toUpperCase() + a.action.slice(1)) + ' by ' + escapeHtml(a.username) + '</div>' +
            (a.details ? '<div class="activity-details">' + escapeHtml(a.details) + '</div>' : '') +
            '</div>' +
            '<div class="activity-time">' + escapeHtml(timeStr) + '</div>' +
            '</div>';
    }).join('');
}

// ═══════════════════════════════════════════════════════
// EMERGENCY MODE
// ═══════════════════════════════════════════════════════

function showEmergencyModal() {
    var modal = document.getElementById('emergencyModal');
    modal.classList.add('active');

    // Populate village dropdown
    fetch('/api/villages')
    .then(function(res) { return res.json(); })
    .then(function(data) {
        var select = document.getElementById('emergencyVillageSelect');
        if (data.error || !data.length) {
            select.innerHTML = '<option value="">No villages available — upload data first</option>';
            return;
        }
        select.innerHTML = '<option value="">— Select a village —</option>' +
            data.map(function(v) {
                return '<option value="' + v.id + '">' + escapeHtml(v.name) + ' (Severity: ' + v.severity_index.toFixed(2) + ')</option>';
            }).join('');
    })
    .catch(function() {
        document.getElementById('emergencyVillageSelect').innerHTML = '<option value="">Failed to load villages</option>';
    });
}

function closeEmergencyModal() {
    document.getElementById('emergencyModal').classList.remove('active');
}

function triggerEmergency() {
    var select = document.getElementById('emergencyVillageSelect');
    var villageId = parseInt(select.value);
    if (!villageId) {
        showToast('Please select a village', 'error');
        return;
    }

    var btn = document.getElementById('btnEmergencyConfirm');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Processing...';

    var clinics = document.getElementById('clinicCount').value;

    fetch('/api/emergency_override', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ village_id: villageId, clinics: parseInt(clinics) })
    })
    .then(function(res) { return res.json(); })
    .then(function(data) {
        btn.disabled = false;
        btn.innerHTML = '<i data-lucide="alert-triangle" style="width:14px;height:14px;"></i> Activate Emergency';
        if (typeof lucide !== 'undefined') lucide.createIcons();

        if (data.error) {
            showToast(data.error, 'error');
            return;
        }

        closeEmergencyModal();
        lastOptimizationData = data;
        drawRoutesOnMap(data.routes);
        updateSimulationDashboard(data.metrics);
        renderCharts(data.metrics, data.resources, data.routes);
        showToast('Emergency override activated! Routes re-optimized.', 'success');

        // Switch to optimization panel to show map
        document.querySelectorAll('.nav-item')[1].click();
    })
    .catch(function() {
        btn.disabled = false;
        btn.innerHTML = '<i data-lucide="alert-triangle" style="width:14px;height:14px;"></i> Activate Emergency';
        if (typeof lucide !== 'undefined') lucide.createIcons();
        showToast('Emergency override failed', 'error');
    });
}

// ═══════════════════════════════════════════════════════
// EXPORT
// ═══════════════════════════════════════════════════════

function exportCSV() {
    showToast('Preparing export...', 'info');
    window.location.href = '/api/export';
}