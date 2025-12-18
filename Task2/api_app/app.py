import csv
import io
from contextlib import asynccontextmanager

import clickhouse_connect
from clickhouse_connect.driver import Client
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import Response

from Task2.api_app.auth import get_current_user
from Task2.api_app.config import CLICKHOUSE_HOST, CLICKHOUSE_USER, CLICKHOUSE_PASSWORD, CLICKHOUSE_DB, CLICKHOUSE_PORT


@asynccontextmanager
async def lifespan(app: FastAPI):
    clickhouse_client = clickhouse_connect.get_client(
        host=CLICKHOUSE_HOST,
        username=CLICKHOUSE_USER,
        password=CLICKHOUSE_PASSWORD,
        database=CLICKHOUSE_DB,
        port=CLICKHOUSE_PORT,
    )
    app.state.clickhouse_client = clickhouse_client
    yield
    clickhouse_client.close()


app = FastAPI(lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _generate_csv_data(metric_rows):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "metric_type", "avg_value"])
    writer.writerows(metric_rows)

    return output.getvalue()


def get_user_metrics_data(
    client: Client,
    email: str,
) -> str:
    QUERY_STR = """
    SELECT date,
           metric_type,
           avg(metric_value) as "avg_value"
    FROM telemetry
    WHERE email={email:String}
    GROUP BY date, metric_type
    ORDER BY date, metric_type
    """
    query = client.query(QUERY_STR,{'email': email})

    return _generate_csv_data(query.result_rows)

@app.get("/reports")
def get_report(
    request: Request,
    user_data: dict = Depends(get_current_user),
):
    metrics_data = get_user_metrics_data(
        client=request.app.state.clickhouse_client,
        email=user_data['email'],
    )

    return Response(
        content=metrics_data,
        media_type="text/csv",
        headers={
            'Content-Disposition': 'attachment; filename="users_metric.csv"'
        }
    )
