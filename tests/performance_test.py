import sys
import os
os.environ['TESTING'] = 'True'
import time
import concurrent.futures
import json

import importlib.util

def load_service(name, filepath):
    path = os.path.abspath(os.path.join(os.path.dirname(__file__), filepath))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

user_app = load_service("user_app", "../user-service/app.py")
astrology_app = load_service("astrology_app", "../astrology-service/app.py")

def benchmark_endpoint(client, method, url, payload=None, runs=50, concurrency=5):
    """Benchmarks an endpoint and prints statistics."""
    latencies = []
    
    def single_request():
        start = time.perf_counter()
        if method == 'GET':
            response = client.get(url)
        elif method == 'POST':
            response = client.post(url, data=json.dumps(payload), content_type='application/json')
        latency = (time.perf_counter() - start) * 1000 # ms
        return response.status_code, latency

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(single_request) for _ in range(runs)]
        for future in concurrent.futures.as_completed(futures):
            status_code, latency = future.result()
            if status_code in (200, 201):
                latencies.append(latency)

    if not latencies:
        return {
            "error": "All requests failed",
            "runs": runs,
            "success_rate": 0.0
        }

    latencies.sort()
    avg_latency = sum(latencies) / len(latencies)
    p95_latency = latencies[int(len(latencies) * 0.95)]
    min_latency = latencies[0]
    max_latency = latencies[-1]
    
    return {
        "runs": runs,
        "success_rate": (len(latencies) / runs) * 100,
        "min_ms": round(min_latency, 2),
        "max_ms": round(max_latency, 2),
        "avg_ms": round(avg_latency, 2),
        "p95_ms": round(p95_latency, 2)
    }

def main():
    print("=" * 60)
    print("   VEDIC ASTROLOGY MICROSERVICES - PERFORMANCE BENCHMARK")
    print("=" * 60)

    # Initialize app testing contexts
    user_app.app.config['TESTING'] = True
    user_app.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    user_app.app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    astrology_app.app.config['TESTING'] = True

    user_client = user_app.app.test_client()
    astrology_client = astrology_app.app.test_client()

    with user_app.app.app_context():
        user_app.db.create_all()

    # Define test loads
    tests = [
        {
            "name": "User Service Health Check (GET /health)",
            "client": user_client,
            "method": "GET",
            "url": "/health",
            "payload": None,
            "sla_p95": 100.0  # ms
        },
        {
            "name": "Astrology Service Health Check (GET /health)",
            "client": astrology_client,
            "method": "GET",
            "url": "/health",
            "payload": None,
            "sla_p95": 100.0
        },
        {
            "name": "User Registration (POST /api/users)",
            "client": user_client,
            "method": "POST",
            "url": "/api/users",
            "payload": {
                "name": "Benchmark User",
                "dob": "1990-01-01",
                "place_of_birth": "Mumbai"
            },
            "sla_p95": 150.0
        },
        {
            "name": "Astrology Calculation (POST /api/astrology/calculate)",
            "client": astrology_client,
            "method": "POST",
            "url": "/api/astrology/calculate",
            "payload": {
                "dob": "1990-01-01 12:00:00",
                "place_of_birth": "Mumbai",
                "latitude": 19.0760,
                "longitude": 72.8777
            },
            "sla_p95": 200.0
        }
    ]

    all_passed = True
    for test in tests:
        print(f"\nRunning benchmark: {test['name']}...")
        results = benchmark_endpoint(
            client=test['client'],
            method=test['method'],
            url=test['url'],
            payload=test['payload'],
            runs=100,
            concurrency=10
        )
        
        if "error" in results:
            print(f"❌ Error: {results['error']}")
            all_passed = False
            continue

        print(f"  Success Rate: {results['success_rate']}%")
        print(f"  Latency Min:  {results['min_ms']} ms")
        print(f"  Latency Max:  {results['max_ms']} ms")
        print(f"  Latency Avg:  {results['avg_ms']} ms")
        print(f"  Latency P95:  {results['p95_ms']} ms (SLA Limit: {test['sla_p95']} ms)")
        
        if results['p95_ms'] <= test['sla_p95']:
            print("  SLA Status:   ✅ PASSED")
        else:
            print("  SLA Status:   ⚠️ WARNING (Exceeded Target)")
            all_passed = False

    print("\n" + "=" * 60)
    if all_passed:
        print("  ALL PERFORMANCE TESTS COMPLY WITH SLA TARGETS")
        sys.exit(0)
    else:
        print("  SOME PERFORMANCE SLA TARGETS EXCEEDED OR FAILED")
        sys.exit(1)

if __name__ == '__main__':
    main()
