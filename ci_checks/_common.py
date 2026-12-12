import os


def skip_or_fail(case, reason):
    if os.environ.get("CI_CHECKS_STRICT", "").lower() in {"1", "true", "yes"}:
        case.fail(reason)
    case.skipTest(reason)
