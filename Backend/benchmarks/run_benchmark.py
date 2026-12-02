
import asyncio
import json
import os
import time
import statistics
from datetime import datetime, timezone
from pathlib import Path

import httpx

BASE_URL = "http://127.0.0.1:8001"
PROJECT_ID = os.environ["BENCHMARK_PROJECT_ID"]
TOKEN_PATH = Path("/tmp/issue185_benchmark_token")
TOKEN = TOKEN_PATH.read_text().strip()

CONCURRENCY = 10
REQUESTS_PER_ENDPOINT = 200
WARMUP_REQUESTS = 10

HEADERS = {"Authorization": f"Bearer {TOKEN}"}

ENDPOINTS = {
    "GET /api/projects": "/api/projects",
    "GET /api/projects/{id}/health-summary":
        f"/api/projects/{PROJECT_ID}/health-summary",
}


async def request_once(client, url):
    start = time.perf_counter()
    try:
        response = await client.get(url, headers=HEADERS)
        elapsed = (time.perf_counter() - start) * 1000
        return {
            "latency_ms": elapsed,
            "status": response.status_code,
            "success": response.status_code == 200,
        }
    except Exception as exc:
        elapsed = (time.perf_counter() - start) * 1000
        return {
            "latency_ms": elapsed,
            "status": "ERROR",
            "success": False,
            "error": type(exc).__name__,
        }


async def run_endpoint(client, name, path):
    url = BASE_URL + path

    # Warm-up requests are excluded from measurements.
    for _ in range(WARMUP_REQUESTS):
        result = await request_once(client, url)
        if not result["success"]:
            raise RuntimeError(
                f"Warm-up failed for {name}: {result['status']}"
            )

    semaphore = asyncio.Semaphore(CONCURRENCY)

    async def limited_request():
        async with semaphore:
            return await request_once(client, url)

    start = time.perf_counter()
    results = await asyncio.gather(
        *[
            limited_request()
            for _ in range(REQUESTS_PER_ENDPOINT)
        ]
    )
    elapsed = time.perf_counter() - start

    successful = [
        result["latency_ms"]
        for result in results
        if result["success"]
    ]
    failed = len(results) - len(successful)

    if not successful:
        raise RuntimeError(f"All requests failed for {name}")

    sorted_latencies = sorted(successful)

    metrics = {
        "endpoint": name,
        "requests": len(results),
        "successful": len(successful),
        "failed": failed,
        "elapsed_seconds": round(elapsed, 3),
        "p50_ms": round(statistics.median(sorted_latencies), 2),
        "p95_ms": round(
            sorted_latencies[
                min(
                    len(sorted_latencies) - 1,
                    int(0.95 * len(sorted_latencies))
                )
            ],
            2,
        ),
        "throughput_rps": round(len(successful) / elapsed, 2),
    }

    return metrics


async def main():
    limits = httpx.Limits(
        max_connections=CONCURRENCY,
        max_keepalive_connections=CONCURRENCY,
    )

    timeout = httpx.Timeout(30.0)

    async with httpx.AsyncClient(
        limits=limits,
        timeout=timeout,
    ) as client:
        results = []

        for name, path in ENDPOINTS.items():
            print(f"\nBenchmarking {name} ...")
            metrics = await run_endpoint(client, name, path)
            results.append(metrics)
            print(json.dumps(metrics, indent=2))

    output_dir = Path("artifacts/benchmark")
    output_dir.mkdir(parents=True, exist_ok=True)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_url": BASE_URL,
        "concurrency": CONCURRENCY,
        "requests_per_endpoint": REQUESTS_PER_ENDPOINT,
        "warmup_requests_per_endpoint": WARMUP_REQUESTS,
        "results": results,
    }

    output_path = output_dir / "api_benchmark_results.json"
    output_path.write_text(json.dumps(report, indent=2))

    print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
