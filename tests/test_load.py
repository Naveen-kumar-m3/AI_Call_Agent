import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import httpx
from sqlalchemy import text
from app.database.connection import SessionLocal

API_URL = "http://127.0.0.1:8000/enquiries/ask"
TOTAL_REQUESTS = 10
CONCURRENCY = 2  # Increase gradually to test higher simultaneous call load


def get_abc_id() -> str:
    db = SessionLocal()
    try:
        tid = db.execute(
            text("SELECT id FROM organizations WHERE organization_name = 'ABC Technologies'")
        ).scalar()
        return str(tid)
    finally:
        db.close()


def send_request(tenant_id: str, idx: int) -> tuple[bool, int]:
    start = time.perf_counter()
    try:
        r = httpx.post(
            API_URL,
            json={
                "tenant_id": tenant_id,
                "question": "What services does ABC provide?",
                "language": "en",
            },
            timeout=120.0,
        )
        ms = int((time.perf_counter() - start) * 1000)
        return r.status_code == 200, ms
    except Exception:
        ms = int((time.perf_counter() - start) * 1000)
        return False, ms


def run():
    tid = get_abc_id()
    latencies = []
    ok_count = 0

    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        futures = [pool.submit(send_request, tid, i) for i in range(TOTAL_REQUESTS)]
        for f in as_completed(futures):
            ok, ms = f.result()
            if ok:
                ok_count += 1
            latencies.append(ms)

    latencies.sort()
    avg_ms = sum(latencies) // len(latencies)
    p95_ms = latencies[int(0.95 * (len(latencies) - 1))]
    print(f"Requests: {TOTAL_REQUESTS} | Concurrency: {CONCURRENCY}")
    print(f"Success: {ok_count}/{TOTAL_REQUESTS} | Failed: {TOTAL_REQUESTS - ok_count}")
    print(f"Avg latency: {avg_ms} ms | P95 latency: {p95_ms} ms")


if __name__ == "__main__":
    run()