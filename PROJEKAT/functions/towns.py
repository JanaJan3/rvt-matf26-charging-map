import math
import re
import unicodedata

CYRILLIC_TO_LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "dj", "е": "e", "ж": "z",
    "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n",
    "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "c", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "c", "џ": "dz", "ш": "s", "đ": "dj",
}

# Words OCM adds around a town name: "Novi Sad Municipality", "Градска општина Гроцка".
NOISE_WORDS = ("urban municipality", "municipality", "gradska opstina")

TOWN_ALIASES = {"belgrade": "beograd", "belgrad": "beograd", "novisad": "novi sad", "beo grad": "beograd"}

# Serbian postal codes 11000-11999 belong to the City of Belgrade.
BELGRADE_POSTCODE_PREFIX = "11"

# Normalizuje ime grada, tj. uklanja razmake, mala slova, ćirilicu, dijakritike i nepotrebne reči.
def normalize_town(text):
    """'  Београд ', 'Belgrade', 'BEOGRAD' -> 'beograd'. Used both when writing and when searching."""
    # 1. no spaces at the ends, lower case
    text = (text or "").strip().lower()
    # 2. Cyrillic to Latin
    text = "".join(CYRILLIC_TO_LATIN.get(ch, ch) for ch in text)
    # 3. no diacritics: "č" -> "c" + mark, and the mark is dropped
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))
    # đ has no mark to drop, so it goes through the table once more
    text = "".join(CYRILLIC_TO_LATIN.get(ch, ch) for ch in text)
    # 4. without NOISE_WORDS, single spaces
    for word in NOISE_WORDS:
        text = text.replace(word, " ")
    text = " ".join(text.split())
    # 5. aliases: belgrade -> beograd
    return TOWN_ALIASES.get(text, text)

# Veći gradovi Srbije: ime za prikaz, koordinate centra grada i poluprečnik u km.
# Punjač koji je bliže centru od poluprečnika pripada tom gradu, čak i ako na OCM-u piše deo grada
# (Zemun, Palilula, Borča...). Beograd je najveći, pa ima najveći poluprečnik.
MAJOR_TOWNS = [
    ("Beograd", 44.8176, 20.4569, 15),
    ("Novi Sad", 45.2671, 19.8335, 10),
    ("Niš", 43.3209, 21.8958, 10),
    ("Kragujevac", 44.0128, 20.9114, 7),
    ("Subotica", 46.1003, 19.6658, 7),
    ("Zrenjanin", 45.3816, 20.3686, 7),
    ("Pančevo", 44.8708, 20.6403, 7),
    ("Čačak", 43.8914, 20.3497, 7),
    ("Novi Pazar", 43.1367, 20.5122, 7),
    ("Kraljevo", 43.7258, 20.6894, 7),
    ("Smederevo", 44.6628, 20.9300, 7),
    ("Leskovac", 42.9981, 21.9461, 7),
    ("Valjevo", 44.2700, 19.8833, 7),
    ("Kruševac", 43.5800, 21.3339, 7),
    ("Vranje", 42.5514, 21.9003, 7),
    ("Šabac", 44.7533, 19.6908, 7),
    ("Užice", 43.8586, 19.8425, 7),
    ("Sombor", 45.7733, 19.1122, 7),
    ("Požarevac", 44.6200, 21.1878, 7),
    ("Pirot", 43.1531, 22.5861, 7),
    ("Zaječar", 43.9042, 22.2847, 7),
    ("Kikinda", 45.8297, 20.4653, 7),
    ("Sremska Mitrovica", 44.9764, 19.6122, 7),
    ("Jagodina", 43.9772, 21.2611, 7),
    ("Vršac", 45.1167, 21.3036, 7),
    ("Bor", 44.0750, 22.0958, 7),
    ("Loznica", 44.5333, 19.2258, 7),
    ("Prokuplje", 43.2342, 21.5881, 7),
]

EARTH_RADIUS_KM = 6371


def distance_km(lat1, lon1, lat2, lon2):
    """Udaljenost dve tačke na Zemlji u km, po haversine formuli (Zemlja kao lopta)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


# Bolji grad: od većih gradova iz MAJOR_TOWNS vraća onaj koji je najbliži punjaču, i udaljenost do njega.
def nearest_town(latitude, longitude):
    """(name, radius_km, distance_km) of the major town closest to the given coordinates."""
    return min(
        ((name, radius, distance_km(latitude, longitude, lat, lon)) for name, lat, lon, radius in MAJOR_TOWNS),
        key=lambda town: town[2],
    )


# Reči oko imena opštine, za prikaz: "Zemun Urban Municipality" -> "Zemun", "Градска општина Гроцка" -> "Гроцка".
DISPLAY_NOISE = re.compile(r"\b(urban municipality|municipality|gradska op[sš]tina)\b|градска општина", re.IGNORECASE)


# Ćirilica -> latinica za prikaz, sa kvačicama (CYRILLIC_TO_LATIN gore ih skida, jer je za pretragu).
CYRILLIC_TO_LATIN_DISPLAY = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "đ", "е": "e", "ж": "ž",
    "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n",
    "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "ć", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "č", "џ": "dž", "ш": "š",
}


def clean_name(raw):
    """Ime sa OCM-a za prikaz: "ZEMUN" -> "Zemun", "Борча" -> "Borča", bez "Urban Municipality"."""
    text = " ".join(DISPLAY_NOISE.sub(" ", raw).split())
    text = "".join(
        CYRILLIC_TO_LATIN_DISPLAY.get(ch.lower(), ch).capitalize() if ch.isupper() else CYRILLIC_TO_LATIN_DISPLAY.get(ch, ch)
        for ch in text
    )
    # Sve velikim ili sve malim slovima ("ZEMUN", "zemun") -> "Zemun"
    if text.isupper() or text.islower():
        text = text.title()
    return text


# Grad punjača, kao (town, district, townName):
#   town     - normalizovan grad, za pretragu ("beograd")
#   district - normalizovana opština, za pretragu ("zemun"); prazna kad je nema
#   townName - za prikaz ("Beograd (Zemun)")
# Redom:
#   1. punjač je blizu centra većeg grada  -> taj grad, a opština je ono što piše na OCM-u
#                                             (Zemun -> Beograd (Zemun), Baluga -> Čačak (Baluga))
#   2. na OCM-u piše grad                  -> taj grad (Paraćin, Zlatibor ostaju svoji)
#   3. grada nema, ali ima koordinate      -> najbliži veći grad, ma koliko daleko bio
#   4. nema ni koordinata                  -> poštanski broj 11xxx je Beograd
def town_from_address(address):
    """The town we store for a charger: (town for searching, district for searching, town name to show)."""
    latitude, longitude = address.get("Latitude"), address.get("Longitude")
    nearest = nearest_town(latitude, longitude) if latitude is not None and longitude is not None else None

    raw = clean_name((address.get("Town") or "").strip())
    raw_town = normalize_town(raw)

    if nearest and nearest[2] <= nearest[1]:
        name = nearest[0]
        town = normalize_town(name)
        # Na OCM-u piše deo grada (Zemun), a ne sam grad (Belgrade, Beograd): ide u zagradu.
        if raw_town and raw_town != town:
            return town, raw_town, f"{name} ({raw})"
        return town, "", name

    if raw_town:
        return raw_town, "", raw

    if nearest:
        return normalize_town(nearest[0]), "", nearest[0]
    # No town text, but a postal code 11xxx still tells us it is Belgrade.
    # Vazno je da se grad proveri pre postanskog broja, jer prigradska naselja imaju drugi postanski broj,
    # npr 11000 je Beograd, i Mladenovac ce biti precrtan, jer 11000 pripada Beogradu. Mladenovac ima postanski broj 11300, i on ce biti precrtan, jer 11300 pripada Beogradu. Zato je vazno da se prvo proveri grad, pa tek onda postanski broj.
    postcode = str(address.get("Postcode") or "").strip()
    if postcode.startswith(BELGRADE_POSTCODE_PREFIX):
        return "beograd", "", "Beograd"
    return "", "", ""
