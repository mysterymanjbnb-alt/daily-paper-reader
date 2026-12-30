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

DIAGNOSTIC_HEADERS = (
    "server",
    "via",
    "content-type",
    "x-github-request-id",
    "docker-distribution-api-version",
    "www-authenticate",
)


def _extract_headers(headers):
    if not headers:
        return {}
    out = {}
    for key in DIAGNOSTIC_HEADERS:
        val = headers.get(key)
        if val:
            out[key] = val[:120]
    return out


class TestRegistryHealth(unittest.TestCase):
    def test_upstream_connectivity(self):
        results = {}
        for name, url in ENDPOINTS:
            req = urllib.request.Request(url, headers={"User-Agent": "ci-health-check/1.0"}, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    entry = {
                        "reachable": True,
                        "status": resp.status,
                        "headers": _extract_headers(resp.headers),
                    }
                    final_url = resp.geturl()
                    if final_url and final_url != url:
                        entry["final_url"] = final_url
                    results[name] = entry
            except urllib.error.HTTPError as err:
                body_snippet = ""
                try:
                    body_snippet = err.read(160).decode("utf-8", "replace").strip().replace("\n", " ")
                except Exception:
                    pass
                entry = {
                    "reachable": err.code not in (403, 407),
                    "http_error": True,
                    "status": err.code,
                    "headers": _extract_headers(err.headers),
                }
                if body_snippet:
                    entry["body_snippet"] = body_snippet
                results[name] = entry
            except Exception as err:
                reason = getattr(err, "reason", None)
                results[name] = {
                    "reachable": False,
                    "error": type(err).__name__,
                    "reason": str(reason if reason is not None else err)[:160],
                }

        print("UPSTREAM_MATRIX=" + json.dumps(results, sort_keys=True))
        self.assertTrue(results["github_web"]["reachable"], f"github_web check failed: {results['github_web']}")
        self.assertTrue(results["github_api"]["reachable"], f"github_api check failed: {results['github_api']}")


if __name__ == "__main__":
    unittest.main()
