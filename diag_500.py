import traceback
from app import app

app.config["PROPAGATE_EXCEPTIONS"] = True
client = app.test_client()
try:
    r = client.get("/api/tab-picks")
    print("STATUS:", r.status_code)
    print(r.get_data(as_text=True)[:1500])
except Exception:
    traceback.print_exc()