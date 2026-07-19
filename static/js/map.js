function initRequestMap(mapId, latInputId, lngInputId, statusId, submitBtnId) {
    const defaultLat = 12.9716;
    const defaultLng = 77.5946;
    let map = L.map(mapId).setView([defaultLat, defaultLng], 13);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    let marker = null;

    function setLocation(lat, lng) {
        document.getElementById(latInputId).value = lat;
        document.getElementById(lngInputId).value = lng;
        if (marker) map.removeLayer(marker);
        marker = L.marker([lat, lng]).addTo(map).bindPopup('Your location').openPopup();
        map.setView([lat, lng], 15);
        document.getElementById(statusId).textContent = 'Location set: ' + lat.toFixed(6) + ', ' + lng.toFixed(6);
        document.getElementById(submitBtnId).disabled = false;
    }

    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            function(pos) { setLocation(pos.coords.latitude, pos.coords.longitude); },
            function() {
                setLocation(defaultLat, defaultLng);
                document.getElementById(statusId).textContent = 'Using default location (Bangalore). Click map to adjust.';
                document.getElementById(submitBtnId).disabled = false;
            }
        );
    } else {
        setLocation(defaultLat, defaultLng);
        document.getElementById(statusId).textContent = 'Click on the map to set your location.';
        document.getElementById(submitBtnId).disabled = false;
    }

    map.on('click', function(e) {
        setLocation(e.latlng.lat, e.latlng.lng);
    });
}
