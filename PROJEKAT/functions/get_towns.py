import re

from functions.db import table
from functions.responses import json_response

# "Beograd (Zemun)" -> "Beograd": u padajućem meniju je samo grad, bez opštine.
DISTRICT_SUFFIX = re.compile(r"\s*\(.*\)$")


# Svi redovi iz tabele, ali samo atributi potrebni za listu gradova.
# Ovde mora Scan (a ne Query), jer nam trebaju svi gradovi, a ne jedan zadati grad.
# ProjectionExpression smanjuje odgovor (ne čitamo naziv, adresu, koordinate...).
# Scan vraća najviše 1 MB odjednom, pa pitamo ponovo dok god ima još podataka.
def scan_towns():
    items = []
    scan = {"ProjectionExpression": "town, townName, district"}
    while True:
        result = table.scan(**scan)
        items.extend(result["Items"])
        if "LastEvaluatedKey" not in result:
            break
        scan["ExclusiveStartKey"] = result["LastEvaluatedKey"]
    return items


# GET /towns: gradovi koji imaju bar jedan punjač i broj punjača u svakom, za padajući meni na stranici.
# Odgovor: {"towns": [{"town": "beograd", "name": "Beograd", "count": 42}, ...]}, sortirano po imenu.
#   town  - normalizovan grad, ono što se šalje u GET /chargers?town=...
#   name  - ime za prikaz
#   count - broj punjača (redova u tabeli) u tom gradu, zajedno sa opštinama (Zemun se broji u Beograd)
def handler(event, context):
    towns = {}
    for item in scan_towns():
        town = item.get("town")
        # Punjač bez grada ne može da se pretraži, pa ga nema ni u listi.
        if not town:
            continue
        entry = towns.setdefault(town, {"town": town, "name": None, "count": 0})
        entry["count"] += 1
        name = item.get("townName") or town
        if item.get("district"):
            name = DISTRICT_SUFFIX.sub("", name)
        # Ime bez opštine je najbolje za prikaz; prvo nađeno se zadržava.
        if entry["name"] is None:
            entry["name"] = name

    # Sortiramo po normalizovanom imenu ("cacak"), da Čačak bude kod C, a ne posle Z.
    result = sorted(towns.values(), key=lambda entry: entry["town"])
    return json_response(200, {"towns": result})
