// Stranica ne zna gde je API: adresa dolazi iz URL-a stranice, ?api=http://...
const API_URL = new URLSearchParams(location.search).get("api");
const SERBIA_CENTER = [44.0165, 21.0059];

const status = document.querySelector("#status");

// Mapa Srbije sa OpenStreetMap pločicama. Svi markeri idu u jednu grupu, da bi lako mogli da se obrišu.
const map = L.map("map").setView(SERBIA_CENTER, 7);  // 7 znaci da je mapa zumirana 7 puta, sto je dovoljno da se vidi cela Srbija. 15 bi bilo zumirano na jedan grad, npr. Beograd.
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);
const markers = L.layerGroup().addTo(map);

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

// Jedan marker po punjaču, mapa se uveliča na njih i ispiše se "Prikazano N punjača".
const showChargers = (data) => {
  markers.clearLayers();
  const points = [];

  for (const charger of data.chargers) {
    // Punjač bez koordinata ne može da se prikaže na mapi.
    if (charger.latitude == null || charger.longitude == null) continue;
    const point = [charger.latitude, charger.longitude];
    L.marker(point).bindPopup(popupFor(charger)).addTo(markers);
    points.push(point);
  }

  if (points.length > 0) {
    map.fitBounds(points, { padding: [30, 30], maxZoom: 15 });
  }
  status.textContent = `Prikazano ${points.length} punjača`;
};

// Traži punjače za zadati grad od API-ja i prikazuje ih na mapi.
const loadChargers = async (town) => {
  status.textContent = "Učitavam...";
  const response = await fetch(`${API_URL}/chargers?town=${encodeURIComponent(town)}`);
  if (!response.ok) {
    throw new Error(`API je vratio ${response.status}`);
  }
  showChargers(await response.json());
};

// Pretraga: klik na dugme (ili Enter) šalje upit za grad iz polja.
document.querySelector("#search").addEventListener("submit", (event) => {
  event.preventDefault();
  loadChargers(document.querySelector("#town").value).catch((error) => {
    console.error(error);
    status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
  });
});

if (!API_URL) {
  status.textContent = "Dodaj ?api=<URL iz npm run url> na kraj adrese stranice.";
}
