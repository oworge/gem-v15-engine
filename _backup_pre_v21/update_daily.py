import pathlib
from v154_engine import generate_v154_daily_slate

res = generate_v154_daily_slate(str(pathlib.Path(__file__).resolve().parent))
print(f"V15.4 Permanent Daily Update: {res['date']} | {len(res['picks'])} picks generated.")
