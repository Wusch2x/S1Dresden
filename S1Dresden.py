from flask import Flask, jsonify
import os
from datetime import datetime
import requests

app = Flask(__name__)

CLIENT_ID = os.environ.get('CLIENT_ID')
CLIENT_SECRET = os.environ.get('CLIENT_SECRET')
EVA_NO = '8010108'
LINE_NAME = 'S1'
DIRECTION = 'Dresden'

def get_access_token():
    response = requests.post(
        "https://api.deutschebahn.com/oauth/token",
        data={"grant_type": "client_credentials"},
        auth=(CLIENT_ID, CLIENT_SECRET)
    )
    return response.json()['access_token']

@app.route("/abfahrten")
def abfahrten():
    token = get_access_token()
    now = datetime.now()
    date = now.strftime("%Y-%m-%d")
    hour = now.strftime("%H")
    headers = {"Authorization": f"Bearer {token}"}
    plan = requests.get(
        f"https://api.deutschebahn.com/freeplan/v1/plan/{EVA_NO}/{date}/{hour}",
        headers=headers).json()
    changes = requests.get(
        f"https://api.deutschebahn.com/freeplan/v1/fchg/{EVA_NO}",
        headers=headers).json()
    # Filter für die Linie S1 Richtung Dresden, nur 2 Abfahrten:
    s1_deps = [d for d in plan['departures']
               if d.get('train').get('line', '') == LINE_NAME and
                  DIRECTION in d.get('train').get('direction', '')][:2]
    results = []
    for dep in s1_deps:
        planned_time = dep["scheduledDeparture"]
        train_num = dep["train"]["number"]
        change = next((c for c in changes
                       if c.get('train').get('number', '') == train_num
                       and c["plannedDeparture"] == planned_time), None)
        delay = change["delay"] if change else 0
        results.append({
            "time": planned_time[11:16],
            "train": f'S1 nach {dep["train"]["direction"]}',
            "platform": dep.get("platform"),
            "delay": delay
        })
    return jsonify(results)

if __name__ == "__main__":
    app.run()
