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

# Ekstrahuje i normalizuje ime grada iz OCM adrese. Ako nema imena grada, ali ima poštanski broj 11xxx, vraća "beograd".
def town_from_address(address):
    """The town we store for a charger: OCM's town text, normalized."""
    town = normalize_town(address.get("Town"))
    if town:
        return town
    # No town text, but a postal code 11xxx still tells us it is Belgrade.
    # Vazno je da se grad proveri pre postanskog broja, jer prigradska naselja imaju drugi postanski broj,
    # npr 11000 je Beograd, i Mladenovac ce biti precrtan, jer 11000 pripada Beogradu. Mladenovac ima postanski broj 11300, i on ce biti precrtan, jer 11300 pripada Beogradu. Zato je vazno da se prvo proveri grad, pa tek onda postanski broj.
    postcode = str(address.get("Postcode") or "").strip()
    if postcode.startswith(BELGRADE_POSTCODE_PREFIX):
        return "beograd"
    return ""
