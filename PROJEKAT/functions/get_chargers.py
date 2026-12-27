from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town


# Svi redovi iz indeksa za koje je atribut jednak vrednosti, npr. TownIndex, town = "beograd".
# Query po indeksu (ne Scan, koji bi pročitao celu tabelu).
# Scan je spor, jer čita celu tabelu i ScannedCount bi bio jednak ukupnom broju redova u tabeli,
# dok Query čita samo redove koji zadovoljavaju uslov i ScannedCount je manji od ukupnog broja redova u tabeli.
# Query vraća najviše 1 MB odjednom, pa pitamo ponovo dok god ima još podataka.
def query_index(index_name, attribute, value):
    items = []
    query = {"IndexName": index_name, "KeyConditionExpression": Key(attribute).eq(value)}
    while True:
        result = table.query(**query)
        items.extend(result["Items"])
        if "LastEvaluatedKey" not in result:
            break
        query["ExclusiveStartKey"] = result["LastEvaluatedKey"]
    print(f"{index_name} {value!r} Count: {result['Count']} ScannedCount: {result['ScannedCount']}")
    return items


# event je dict koji AWS Lambda dobija od API Gateway-a, a context je objekat sa informacijama o samoj funkciji.
# Context se ne koristi, ali ga AWS Lambda šalje, pa ga moramo primiti.
def handler(event, context):
    # ?town=... ; queryStringParameters je None kada u adresi nema parametara
    params = event.get("queryStringParameters") or {}
    town = normalize_town(params.get("town"))
    if not town:
        return json_response(400, {"message": "Upiši grad, npr. ?town=Beograd"})

    # Tražimo i po gradu (TownIndex) i po opštini (DistrictIndex): "Beograd" nađe sve punjače u Beogradu,
    # a "Zemun" one koji su u Zemunu (u tabeli: town "beograd", district "zemun").
    # Isti punjač ne može biti u oba rezultata (opština se upisuje samo kad je različita od grada),
    # ali ih ipak spajamo po chargerId, za svaki slučaj.
    chargers = {}
    for charger in query_index("TownIndex", "town", town) + query_index("DistrictIndex", "district", town):
        chargers[charger["chargerId"]] = charger

    chargers = list(chargers.values())
    return json_response(200, {"town": town, "count": len(chargers), "chargers": chargers})
