from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town


def handler(event, context):
    # ?town=... ; queryStringParameters is None when there are no parameters
    params = event.get("queryStringParameters") or {}
    town = normalize_town(params.get("town"))
    if not town:
        return json_response(400, {"message": "Upiši grad, npr. ?town=Beograd"})

    # Query on the town index (not a Scan, which would read the whole table).
    # A Query returns at most 1 MB at once, so we keep asking while there is more.
    chargers = []
    query = {"IndexName": "TownIndex", "KeyConditionExpression": Key("town").eq(town)}
    while True:
        result = table.query(**query)
        chargers.extend(result["Items"])
        if "LastEvaluatedKey" not in result:
            break
        query["ExclusiveStartKey"] = result["LastEvaluatedKey"]

    return json_response(200, {"town": town, "count": len(chargers), "chargers": chargers})
