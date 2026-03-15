from moexalgo import session, Market
import os
from dotenv import load_dotenv

load_dotenv()

token_env = os.getenv("ALGOPACK_API_KEY", "").strip()
if token_env.startswith("Bearer "):
    token_env = token_env[len("Bearer "):].strip()

session.TOKEN = token_env

eq = Market("EQ")
fo = Market("FO")

print("=== EQ OBSTATS ===")
print(list(eq.obstats(date="2026-03-14", native=True))[:3])

print("=== FO FUTOI ===")
print(list(fo.futoi(date="2026-03-14", native=True))[:3])

print("=== EQ ALERTS ===")
print(list(eq.alerts(date="2026-03-14", native=True))[:3])

print("=== FO ALERTS ===")
print(list(fo.alerts(date="2026-03-14", native=True))[:3])
