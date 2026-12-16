# Part 1: API Gateway as a Lambda trigger

The user sends an HTTP request. **API Gateway** checks the method and path, picks the matching **route**,
and starts that route's **Lambda**. Each route has its own function, and each function reads a different
part of the request.

## Diagram

![Architecture: User → API Gateway (HTTP API) → three Lambda functions](docs/architecture.png)

<details>
<summary>The same diagram as text</summary>

```
                        ┌─────────────────── AWS (MiniStack, localhost:4566) ────────────────────┐
                        │                                                                        │
                        │ ┌──────── API Gateway (HTTP API) ───────┐                              │
┌──────────┐            │ │                                       │                              │
│   User   │ HTTP req ─►│ │ GET  /chargers?city=Belgrade ─────────┼──► λ listChargers   (query)  │
│ browser  │            │ │ GET  /chargers/{id} ──────────────────┼──► λ getCharger     (path)   │
│   curl   │ ◄─ HTTP res│ │ POST /chargers  + JSON body ──────────┼──► λ createCharger  (body)   │
└──────────┘            │ │                                       │                              │
                        │ └───────────────────────────────────────┘                              │
                        │                                                                        │
                        └────────────────────────────────────────────────────────────────────────┘
```

</details>

## Routes

| Route                | Lambda          | What it reads from `event`         | Example request                                      |
| -------------------- | --------------- | ---------------------------------- | ---------------------------------------------------- |
| `GET /chargers`      | `listChargers`  | `event.queryStringParameters.city` | `curl ".../chargers?city=Belgrade"`                  |
| `GET /chargers/{id}` | `getCharger`    | `event.pathParameters.id`          | `curl ".../chargers/42"`                             |
| `POST /chargers`     | `createCharger` | `JSON.parse(event.body)`           | `curl -X POST .../chargers -d '{"city":"Novi Sad"}'` |

## What happens on one request

1. The user sends `GET /chargers/42`.
2. API Gateway matches the method and path to the `GET /chargers/{id}` route.
3. API Gateway starts `getCharger` and passes it an `event` object. The request is inside it: path,
   query, headers and body.
4. The Lambda returns `{ statusCode, body }`, and API Gateway turns that into the HTTP response.

The Lambdas return fixed (dummy) data in this part. In part 2, a DynamoDB table goes behind them.
