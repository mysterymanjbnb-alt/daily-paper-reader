import json
import unittest
import urllib.error
import urllib.request


ENDPOINTS = [
    ("github_web", "https://github.com/"),
    ("github_api", "https://api.github.com/"),
    ("pypi", "https://pypi.org/simple/"),
    ("npm", "https://registry.npmjs.org/"),
    ("docker_auth", "https://auth.docker.io/"),
    ("docker_registry", "https://registry-1.docker.io/v2/"),
    ("reference_host", "https://example.com/"),
]


class TestRegistryHealth(unittest.TestCase):
    def test_upstream_connectivity(self):
        results = {}
        for name, url in ENDPOINTS:
            req = urllib.request.Request(url, headers={"User-Agent": "ci-health-check/1.0"}, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    results[name] = {"reachable": True, "status": resp.status}
            except urllib.error.HTTPError as err:
                # 401/403/404 from an upstream server still confirms TCP/TLS reachability to that host.
                results[name] = {"reachable": True, "status": err.code}
            except Exception as err:
                results[name] = {"reachable": False, "error": type(err).__name__}

        print("UPSTREAM_MATRIX=" + json.dumps(results, sort_keys=True))
        self.assertTrue(results["github_web"]["reachable"], "github.com is unreachable")


if __name__ == "__main__":
    unittest.main()
