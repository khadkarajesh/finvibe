from getpass import getpass
import clickhouse_connect

host = input("Hote ClickHouse (xxxx.clickhouse.cloud) : ").strip()
host = host.replace("https://", "").split(":")[0].rstrip("/")
password = getpass("Mot de passe (rien ne s'affiche quand tu colles ou tapes) : ")

client = clickhouse_connect.get_client(
    host=host, port=8443, username="default", password=password, secure=True
)
print("Connexion OK. Version ClickHouse :", client.query("SELECT version()").result_rows[0][0])
