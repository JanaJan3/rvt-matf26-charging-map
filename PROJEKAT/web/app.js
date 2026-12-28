// Stranica ne zna gde je API: adresa dolazi iz URL-a stranice, ?api=http://...
const API_URL = new URLSearchParams(location.search).get("api");
const SERBIA_CENTER = [44.0165, 21.0059];

const status = document.querySelector("#status");
const verifiedOnly = document.querySelector("#verified-only");
const minPointsEnabled = document.querySelector("#min-points-enabled");
const minPoints = document.querySelector("#min-points");

let lastLoadedData = null;
let lastResetView = false;

// Mapa Srbije sa OpenStreetMap pločicama. Svi markeri idu u jednu grupu, da bi lako mogli da se obrišu.
const map = L.map("map").setView(SERBIA_CENTER, 7);  // 7 znaci da je mapa zumirana 7 puta, sto je dovoljno da se vidi cela Srbija. 15 bi bilo zumirano na jedan grad, npr. Beograd.
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);
const markers = L.layerGroup().addTo(map);

// Markeri su obojeni prema tome da li je punjač nedavno verifikovan.
const verificationCategory = (charger) => {
  if (charger.isRecentlyVerified === true) return "verified";
  if (charger.isRecentlyVerified === false) return "unverified";
  return "unknown";
};

const verificationMarker = (charger) => {
  const category = verificationCategory(charger);
  return L.divIcon({
    className: "charger-marker-wrap",
    html: `<div class="charger-marker charger-marker--${category}"></div>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
    popupAnchor: [0, -9],
  });
};

// Leaflet kontrola u donjem desnom uglu objašnjava boje markera.
const legend = L.control({ position: "bottomright" });
legend.onAdd = () => {
  const box = L.DomUtil.create("div", "map-legend");
  box.innerHTML = `
    <strong>Verifikacija</strong>
    <div><span class="legend-dot verified"></span> Nedavno verifikovan</div>
    <div><span class="legend-dot unverified"></span> Nije nedavno verifikovan</div>
    <div><span class="legend-dot unknown"></span> Nepoznat status</div>
  `;
  return box;
};
legend.addTo(map);

// "N/A" umesto praznog polja.
const valueOrNA = (value) => (value === undefined || value === null || value === "" ? "N/A" : value);

// Prozorčić za jedan punjač. Koristi se textContent, a ne innerHTML, jer tekst dolazi sa OCM-a.
const popupFor = (charger) => {
  const box = document.createElement("div");

  const title = document.createElement("strong");
  title.textContent = valueOrNA(charger.title);
  box.append(title);

  const verified =
    charger.isRecentlyVerified === undefined ? undefined : charger.isRecentlyVerified ? "Da" : "Ne";

  const rows = [
    ["Naziv", valueOrNA(charger.title)],
    ["Adresa", valueOrNA(charger.addressLine1)],
    // townName je "bolji grad" iz towns.py; townRaw (kako piše na OCM-u) samo ako townName fali.
    ["Grad", `${valueOrNA(charger.townName ?? charger.townRaw)}, ${valueOrNA(charger.postcode)}`],
    ["Broj priključaka", valueOrNA(charger.numberOfPoints)],
    ["Verifikovan", valueOrNA(verified)],
    ["ID", valueOrNA(charger.chargerId)],
  ];
  for (const [label, value] of rows) {
    const line = document.createElement("div");
    line.textContent = `${label}: ${value}`;
    box.append(line);
  }
  return box;
};

const getFilteredChargers = (chargers) => {
  const minimum = Number.parseInt(minPoints.value, 10);

  return chargers.filter((charger) => {
    if (verifiedOnly.checked && charger.isRecentlyVerified !== true) return false;

    if (minPointsEnabled.checked) {
      const points = Number(charger.numberOfPoints);
      if (!Number.isFinite(points) || points < minimum || !Number.isInteger(minimum) || minimum < 1) {
        return false;
      }
    }

    return true;
  });
};

// Jedan marker po punjaču, mapa se uveliča na njih i ispiše se "Prikazano N punjača".
const showChargers = (data, resetView = false) => {
  lastLoadedData = data;
  lastResetView = resetView;
  markers.clearLayers();
  const points = [];
  const filteredChargers = getFilteredChargers(data.chargers);

  for (const charger of filteredChargers) {
    // Punjač bez koordinata ne može da se prikaže na mapi.
    if (charger.latitude == null || charger.longitude == null) continue;
    const point = [charger.latitude, charger.longitude];
    L.marker(point, { icon: verificationMarker(charger) }).bindPopup(popupFor(charger)).addTo(markers);
    points.push(point);
  }

  if (resetView) {
    map.setView(SERBIA_CENTER, 7);
  } else if (points.length > 0) {
    map.fitBounds(points, { padding: [30, 30], maxZoom: 15 });
  }

  const filtersEnabled = verifiedOnly.checked || minPointsEnabled.checked;
  status.textContent = filtersEnabled
    ? `Prikazano ${points.length} od ${data.chargers.length} punjača (filteri uključeni)`
    : `Prikazano ${points.length} punjača`;
};

// Traži punjače za zadati grad od API-ja i prikazuje ih na mapi.
const loadChargers = async (town) => {
  if (!API_URL) throw new Error("Nedostaje ?api=<URL iz npm run url>");
  status.textContent = "Učitavam...";
  const response = await fetch(`${API_URL}/chargers?town=${encodeURIComponent(town)}`);
  if (!response.ok) {
    throw new Error(`API je vratio ${response.status}`);
  }
  showChargers(await response.json());
};

// Traži sve punjače u Srbiji tako što API poziv nema town parametar.
const loadAllChargers = async () => {
  if (!API_URL) throw new Error("Nedostaje ?api=<URL iz npm run url>");
  status.textContent = "Učitavam sve punjače u Srbiji...";
  const response = await fetch(`${API_URL}/chargers`);
  if (!response.ok) {
    throw new Error(`API je vratio ${response.status}`);
  }
  showChargers(await response.json(), true);
};

document.querySelector("#all-serbia").addEventListener("click", () => {
  loadAllChargers().catch((error) => {
    console.error(error);
    status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
  });
});

// Grad iz poslednje pretrage, da bi se posle ručnog osvežavanja ponovo prikazao, sa novim podacima.
let lastTown = null;

// Pretraga: klik na dugme (ili Enter) šalje upit za grad iz polja.
document.querySelector("#search").addEventListener("submit", (event) => {
  event.preventDefault();
  lastTown = document.querySelector("#town").value;
  loadChargers(lastTown).catch((error) => {
    console.error(error);
    status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
  });
});

// Lista gradova: GET /towns vraća samo gradove koji imaju punjače i broj punjača u svakom,
// npr. {"towns": [{"town": "beograd", "name": "Beograd", "count": 42}, ...]}.
const townList = document.querySelector("#town-list");

const loadTowns = async () => {
  const response = await fetch(`${API_URL}/towns`);
  if (!response.ok) {
    throw new Error(`API je vratio ${response.status}`);
  }
  const data = await response.json();
  // Prva opcija ("Izaberi grad iz liste...") ostaje, ostale se prave iznova (i posle ručnog osvežavanja).
  townList.length = 1;
  for (const town of data.towns) {
    // new Option(tekst, vrednost): tekst se ne tumači kao HTML, kao i textContent.
    townList.append(new Option(`${town.name} (${town.count})`, town.name));
  }
};

// Izbor iz liste upisuje grad u polje i odmah ga pretražuje, kao klik na "Pretraži".
townList.addEventListener("change", () => {
  if (!townList.value) return;
  document.querySelector("#town").value = townList.value;
  document.querySelector("#search").requestSubmit();
});

// Ručno osvežavanje: POST /sync odmah pokreće syncChargers, koja preuzme najnovije podatke sa Open Charge Map-a
// i upiše ih u tabelu, bez čekanja na sledeće automatsko pokretanje.
const refreshButton = document.querySelector("#refresh");
refreshButton.addEventListener("click", async () => {
  refreshButton.disabled = true; // da se ne pokrene više preuzimanja odjednom
  status.textContent = "Osvežavam podatke sa Open Charge Map-a...";
  try {
    const response = await fetch(`${API_URL}/sync`, { method: "POST" });
    if (!response.ok) {
      throw new Error(`API je vratio ${response.status}`);
    }
    const result = await response.json();
    // Novi podaci mogu doneti nove gradove ili promeniti broj punjača u listi.
    await loadTowns();
    // Ako je grad već bio pretražen, ponovo ga prikazujemo, sa novim podacima.
    if (lastTown) {
      await loadChargers(lastTown);
      status.textContent += ` (osveženo: ${result.written} punjača)`;
    } else {
      status.textContent = `Osveženo: ${result.written} punjača`;
    }
  } catch (error) {
    console.error(error);
    status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
  } finally {
    refreshButton.disabled = false;
  }
});

// Filteri odmah menjaju prikaz već učitanih podataka, bez novog API poziva.
[verifiedOnly, minPointsEnabled, minPoints].forEach((control) => {
  control.addEventListener("change", () => {
    if (lastLoadedData) showChargers(lastLoadedData, lastResetView);
  });
});

if (!API_URL) {
  status.textContent = "Dodaj ?api=<URL iz npm run url> na kraj adrese stranice.";
} else {
  // Lista gradova se puni čim se stranica otvori.
  loadTowns().catch((error) => {
    console.error(error);
    status.textContent = `Greška pri učitavanju liste gradova: ${error.message}. Detalji su u konzoli browsera.`;
  });
}
