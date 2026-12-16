from diagrams import Diagram, Cluster, Edge
from diagrams.aws.network import APIGateway
from diagrams.aws.compute import Lambda
from diagrams.aws.database import Dynamodb
from diagrams.onprem.client import User

graph = {"pad": "0.4", "nodesep": "1.0", "ranksep": "1.8", "fontsize": "22", "splines": "spline"}
node = {"fontsize": "13"}
edge = {"fontsize": "13"}

with Diagram("06 · Part 2: Todo API with DynamoDB", filename="/tmp/out/architecture",
             show=False, direction="LR", outformat="png",
             graph_attr=graph, node_attr=node, edge_attr=edge):
    user = User("User\nbrowser / curl")

    with Cluster("AWS (locally: MiniStack, localhost:4566)", graph_attr={"fontsize": "15"}):
        api = APIGateway("API Gateway\nHTTP API")
        create_fn = Lambda("createTodo")
        list_fn = Lambda("listTodos")
        table = Dynamodb("DynamoDB table\ntodos-local\nPK: id")

    user >> Edge(label="HTTP request\n◄ response", dir="both", color="#232F3E") >> api
    api >> Edge(label="POST /todos", color="#E7157B") >> create_fn
    api >> Edge(label="GET /todos", color="#E7157B") >> list_fn
    create_fn >> Edge(label="PutItem", style="dashed", color="#3334B9") >> table
    list_fn >> Edge(label="Scan", style="dashed", color="#3334B9") >> table
