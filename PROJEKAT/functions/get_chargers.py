from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town


def handler(event, context):
    # ?town=... ; queryStringParameters je None kada u adresi nema parametara
    params = event.get("queryStringParameters") or {}
    town = normalize_town(params.get("town"))
    if not town:
        return json_response(400, {"message": "Upiši grad, npr. ?town=Beograd"})

    # Query po indeksu za grad (ne Scan, koji bi pročitao celu tabelu).
    # Query vraća najviše 1 MB odjednom, pa pitamo ponovo dok god ima još podataka.
    chargers = []
    query = {"IndexName": "TownIndex", "KeyConditionExpression": Key("town").eq(town)}
    while True:
        result = table.query(**query)
        chargers.extend(result["Items"])
        if "LastEvaluatedKey" not in result:
            break
        query["ExclusiveStartKey"] = result["LastEvaluatedKey"]

    return json_response(200, {"town": town, "count": len(chargers), "chargers": chargers})
