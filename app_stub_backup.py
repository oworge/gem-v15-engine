import os
from flask import Flask
from part2_ui import register_dashboard

app = Flask(__name__)
register_dashboard(app)

@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok"}, 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
