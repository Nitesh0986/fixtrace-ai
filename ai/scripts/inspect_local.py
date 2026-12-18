"""Standalone CLI tool to run FIXTRACE's CV verification pipeline on local images."""
import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.ai_service import run_verification_pipeline  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="FIXTRACE Road Infrastructure CV Inspector")
    parser.add_argument("--after", required=True, help="Path to post-intervention image")
    parser.add_argument("--before", required=False, help="Optional path to pre-intervention image")
    parser.add_argument(
        "--expected",
        default="speed_limit_sign",
        help="Expected infrastructure type (e.g. speed_limit_sign, pedestrian_crossing, rumble_strips, crash_barrier)",
    )
    parser.add_argument("--gemini", action="store_true", help="Use Gemini Vision if GEMINI_API_KEY is set")
    args = parser.parse_args()

    result = run_verification_pipeline(
        after_path=args.after,
        expected_infrastructure=args.expected,
        before_path=args.before,
        use_gemini=args.gemini,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
