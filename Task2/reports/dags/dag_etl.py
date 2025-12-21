from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
import psycopg2
import clickhouse_connect

CRM_DB_DSN = 'postgresql://crm_user:crm_password@crm_db:5432/crm_db'
DB_DSN = 'postgresql://user:password@db:5432/db'

default_args = {
    'owner': 'airflow',
    'start_date': datetime(2025, 12, 1),
}


def get_users_data(**context):
    users_data = []

    connection = psycopg2.connect(CRM_DB_DSN)
    cursor = connection.cursor()

    QUERY = "SELECT id, email, created_at, country, is_active FROM users;"

    cursor.execute(QUERY)
    records = cursor.fetchall()

    for record in records:
        users_data.append({
            'id': record[0],
            'email': record[1],
            'created_at': record[2],
            'country': record[3],
            'is_active': record[4],
        })

    cursor.close()
    connection.close()

    context['ti'].xcom_push(key='users_data', value=users_data)


def get_telemetry_data(**context):
    telemetry_data = []

    connection = psycopg2.connect(DB_DSN)
    cursor = connection.cursor()

    QUERY = "SELECT id, user_id, metric_type, metric_value, timestamp FROM telemetry;"

    cursor.execute(QUERY)
    records = cursor.fetchall()

    for record in records:
        telemetry_data.append({
            'id': record[0],
            'user_id': record[1],
            'metric_type': record[2],
            'metric_value': record[3],
            'timestamp': record[4],
        })

    cursor.close()
    connection.close()

    context['ti'].xcom_push(key='telemetry_data', value=telemetry_data)


def transform_data(**context):
    users_dict = {}
    users_data = context['ti'].xcom_pull(key='users_data')
    for user_data in users_data:
        users_dict[user_data['id']] = user_data

    telemetry_data = context['ti'].xcom_pull(key='telemetry_data')

    for item in telemetry_data:
        item.update({
            'email': users_dict[item['user_id']]['email'],
            'country': users_dict[item['user_id']]['country'],
            'is_active': users_dict[item['user_id']]['is_active'],
        })

    context['ti'].xcom_push(key='transformed_data', value=telemetry_data)


def load_data(**context):
    transformed_data = context['ti'].xcom_pull(key='transformed_data')

    client = clickhouse_connect.get_client(
        host='clickhouse',
        username='user',
        password='pass',
        database='default',
        port=8123,
    )

    QUERY = "select telemetry_id from telemetry where telemetry_id = {id:UInt64} limit 1;"

    data = []
    for item in transformed_data:
        result = client.query(QUERY,{"id": item['id']})
        if result.result_rows:
            continue
        data.append([
            item['id'],
            item['metric_type'],
            item['metric_value'],
            item['timestamp'],
            item['user_id'],
            item['email'],
            item['country'],
            item['is_active'],
        ])

    client.insert(
        'telemetry',
        data,
        column_names=[
            'telemetry_id',
            'metric_type',
            'metric_value',
            'timestamp',
            'user_id',
            'email',
            'country',
            'is_active',
        ]
    )

    client.close()


# Определяем DAG
with DAG(
    'etl_olap_telemetry',
    default_args=default_args,
    schedule_interval=timedelta(days=1),
    catchup=False,
    is_paused_upon_creation=False,
) as dag:

    get_users = PythonOperator(
        task_id='get_users_data',
        python_callable=get_users_data,
        provide_context=True,
    )
    get_telemetry = PythonOperator(
        task_id='get_telemetry_data',
        python_callable=get_telemetry_data,
        provide_context=True,
    )
    transform_data = PythonOperator(
        task_id='transform_data',
        python_callable=transform_data,
        provide_context=True,
    )
    load_data = PythonOperator(
        task_id='load_data',
        python_callable=load_data,
        provide_context=True,
    )

    get_users >> get_telemetry >> transform_data >> load_data
