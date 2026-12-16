from diagrams import Diagram, Cluster, Edge
from diagrams.aws.network import APIGateway
from diagrams.aws.compute import Lambda
from diagrams.onprem.client import User

graph = {"pad": "0.4", "nodesep": "0.9", "ranksep": "2.2", "fontsize": "22", "splines": "spline"}
node = {"fontsize": "13"}
edge = {"fontsize": "13"}

with Diagram("06 · Part 1: API Gateway as a Lambda trigger", filename="/tmp/out/architecture",
             show=False, direction="LR", outformat="png",
             graph_attr=graph, node_attr=node, edge_attr=edge):
    user = User("User\nbrowser / curl")

    with Cluster("AWS (locally: MiniStack, localhost:4566)", graph_attr={"fontsize": "15"}):
        api = APIGateway("API Gateway\nHTTP API")
        list_fn = Lambda("listChargers\nreads query params")
        get_fn = Lambda("getCharger\nreads path params")
        create_fn = Lambda("createCharger\nreads JSON body")

    user >> Edge(label="HTTP request\n◄ response", dir="both", color="#232F3E") >> api
    api >> Edge(label="GET /chargers?city=Belgrade", color="#E7157B") >> list_fn
    api >> Edge(label="GET /chargers/{id}", color="#E7157B") >> get_fn
    api >> Edge(label="POST /chargers", color="#E7157B") >> create_fn
