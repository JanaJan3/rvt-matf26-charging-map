import json
import os
import urllib.parse
import urllib.request
from decimal import Decimal

from functions.db import table
from functions.responses import json_response
from functions.towns import town_from_address

OCM_URL = "https://api.openchargemap.io/v3/poi"


def fetch_chargers():
    """Downloads every charger in Serbia from Open Charge Map, as a list of dicts."""
    # TODO: the same URL you called with curl: key, countrycode, maxresults, compact, verbose.
    #       The key comes from os.environ["OCM_API_KEY"], never write it into the code.
    # TODO: download it with urllib.request and return json.load(response)
    params = {
        "key": os.environ["OCM_API_KEY"],
        "countrycode": "RS",
        "maxresults": 5000,
        "compact": True,
        "verbose": False,
    }
    request = urllib.request.Request(f"{OCM_URL}?{urllib.parse.urlencode(params)}", headers={"User-Agent": "ev-chargers-matf/1.0"})
    with urllib.request.urlopen(request,timeout=20) as response:
        return json.load(response)


def to_item(charger):
    """One OCM charger (see docs/ocm-primer.json) -> one item for our DynamoDB table."""
    # TODO: keep only what the page needs ("Prikaz na mapi" in projekat.pdf):
    #       chargerId (the primary key, a string), town (town_from_address, for searching), townRaw (as OCM wrote it),
    #       title, addressLine1, postcode, latitude, longitude, numberOfPoints, isRecentlyVerified
    # Hint: boto3 refuses Python floats; DynamoDB numbers must be Decimal(str(value)).
    # Hint: DynamoDB refuses an empty string as an index key.
    adress = charger.get("AddressInfo") or {}
    # Bolji grad (towns.py): iz koordinata, kad grad na OCM-u fali ili je samo deo većeg grada.
    # district je opština (Zemun), da bi pretraga "Zemun" našla punjače koji su sada pod "beograd".
    town, district, town_name = town_from_address(adress)
    item = {
        "chargerId": str(charger.get("ID")),
        "town": town,
        "district": district,
        "townName": town_name,
        "townRaw": adress.get("Town"),
        "title": adress.get("Title"),
        "addressLine1": adress.get("AddressLine1"),
        "postcode": adress.get("Postcode"),
        "latitude": Decimal(str(adress.get("Latitude"))),
        "longitude": Decimal(str(adress.get("Longitude"))),
        "numberOfPoints": charger.get("NumberOfPoints"),
        "isRecentlyVerified": charger.get("IsRecentlyVerified"),
    }
    return {key: value for key, value in item.items() if value not in (None, "")}


def handler(event, context):
    # TODO: fetch the chargers, turn each one into an item and write them all into the table.
    #       table.batch_writer() writes many items at once.
    # TODO: return something short to look at in the logs, for example how many chargers were written
    items = [to_item(charger) for charger in fetch_chargers()]
    with table.batch_writer() as batch:
        for item in items:
            batch.put_item(Item=item)
    print(f"Written {len(items)} chargers.")
    # Lambdu pokreću i raspored i dugme na stranici (POST /sync). Rasporedu je odgovor svejedno,
    # a API Gateway-u treba pravi HTTP odgovor, koji stranica pročita: {"written": 128}.
    return json_response(200, {"written": len(items)})
