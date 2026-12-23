from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town

# event je dict koji AWS Lambda dobija od API Gateway-a, a context je objekat sa informacijama o samoj funkciji. 
# Context se ne koristi, ali ga AWS Lambda šalje, pa ga moramo primiti.
def handler(event, context):
    # ?town=... ; queryStringParameters je None kada u adresi nema parametara
    params = event.get("queryStringParameters") or {}
    town = normalize_town(params.get("town"))
    if not town:
        return json_response(400, {"message": "Upiši grad, npr. ?town=Beograd"})

    # Query po indeksu za grad (ne Scan, koji bi pročitao celu tabelu).
    # Scan je spor, jer čita celu tabelu i ScannedCount bi bio jednak ukupnom broju redova u tabeli, 
    # dok Query čita samo redove koji zadovoljavaju uslov i ScannedCount je manji od ukupnog broja redova u tabeli.
    # Query vraća najviše 1 MB odjednom, pa pitamo ponovo dok god ima još podataka.
    chargers = []
    query = {"IndexName": "TownIndex", "KeyConditionExpression": Key("town").eq(town)}
    while True:
        result = table.query(**query)
        chargers.extend(result["Items"])
        if "LastEvaluatedKey" not in result:
            break
        query["ExclusiveStartKey"] = result["LastEvaluatedKey"]

    print(f"Town {town!r} Count: {result['Count']} ScannedCount: {result['ScannedCount']}")
    return json_response(200, {"town": town, "count": len(chargers), "chargers": chargers})
