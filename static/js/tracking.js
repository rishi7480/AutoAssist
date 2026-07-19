document.addEventListener('DOMContentLoaded', function() {
    const mapEl = document.getElementById('trackingMap');
    if (!mapEl) return;

    const userLat = parseFloat(mapEl.dataset.userLat);
    const userLng = parseFloat(mapEl.dataset.userLng);
    let mechLat = parseFloat(mapEl.dataset.mechLat) || null;
    let mechLng = parseFloat(mapEl.dataset.mechLng) || null;
    const statusUrl = mapEl.dataset.statusUrl;

    const map = L.map('trackingMap').setView([userLat, userLng], 14);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    const userIcon = L.divIcon({ html: '<i class="fa-solid fa-person fa-2x text-primary"></i>', className: '', iconSize: [30, 30] });
    const mechIcon = L.divIcon({ html: '<i class="fa-solid fa-user-gear fa-2x text-success"></i>', className: '', iconSize: [30, 30] });

    L.marker([userLat, userLng], { icon: userIcon }).addTo(map).bindPopup('Your Location');
    let mechMarker = null;

    if (mechLat && mechLng) {
        mechMarker = L.marker([mechLat, mechLng], { icon: mechIcon }).addTo(map).bindPopup('Mechanic');
        map.fitBounds(L.latLngBounds([[userLat, userLng], [mechLat, mechLng]]), { padding: [50, 50] });
    }

    function refreshStatus() {
        fetch(statusUrl)
            .then(r => r.json())
            .then(data => {
                const badge = document.getElementById('statusBadge');
                if (badge) {
                    badge.textContent = data.status;
                    badge.className = 'badge status-badge status-' + data.status.replace(/ /g, '-');
                }
                if (data.mechanic_name) {
                    const info = document.getElementById('mechanicInfo');
                    if (info) {
                        info.innerHTML = '<strong>' + data.mechanic_name + '</strong><br>Phone: <a href="tel:' + data.mechanic_phone + '">' + data.mechanic_phone + '</a>';
                    }
                }
                if (data.mechanic_lat && data.mechanic_lng) {
                    if (mechMarker) map.removeLayer(mechMarker);
                    mechMarker = L.marker([data.mechanic_lat, data.mechanic_lng], { icon: mechIcon }).addTo(map).bindPopup('Mechanic');
                }
                document.querySelectorAll('.tracking-steps .step').forEach(function(step, i) {
                    const statuses = ['Pending', 'Accepted', 'On The Way', 'Completed'];
                    const idx = statuses.indexOf(data.status);
                    step.classList.toggle('active', i <= idx);
                });
            })
            .catch(function() {});
    }

    setInterval(refreshStatus, 10000);
});
