"""Run one message through one backend and print the raw reply and parsed promises.

Usage:
  python scripts/try_message.py "kl shaam tak deck bhej dunga" --sender Kabir --to Yash
  python scripts/try_message.py "kl shaam tak deck bhej dunga" --sender Kabir --to Yash --backend gemini

Nothing is cached or written to results/.
"""

import argparse
from dataclasses import asdict
from datetime import datetime
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_eval import make_backend  # noqa: E402
from src.dates import IST  # noqa: E402
from src.extractors.llm import LLMExtractor  # noqa: E402
from src.schema import Message  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Try promise extraction on a single message.")
    parser.add_argument("text", help="Message text to analyze")
    parser.add_argument("--sender", default="Dhruv", help="Sender name (default: Dhruv)")
    parser.add_argument("--to", default="group", help="Comma-separated recipients (default: group)")
    parser.add_argument(
        "--source",
        choices=["whatsapp_group", "whatsapp_dm", "email", "call"],
        default="whatsapp_dm",
        help="Message source (default: whatsapp_dm)",
    )
    parser.add_argument(
        "--ts",
        default=None,
        help="ISO 8601 timestamp with offset (default: now in IST, +05:30, no microseconds)",
    )
    parser.add_argument(
        "--backend",
        default="ollama_decide",
        help="Backend spec accepted by run_eval.make_backend (default: ollama_decide)",
    )
    parser.add_argument(
        "--show-prompt",
        action="store_true",
        help="Print the full prompt before calling the model",
    )
    args = parser.parse_args(argv)

    recipients = [part.strip() for part in args.to.split(",") if part.strip()] or ["group"]
    ts = args.ts or datetime.now(IST).replace(microsecond=0).isoformat()
    msg = Message(
        id="try_1",
        source=args.source,
        thread="try",
        ts=ts,
        sender=args.sender,
        to=recipients,
        text=args.text,
    )

    ext = LLMExtractor(make_backend(args.backend))
    if args.show_prompt:
        prompt, _ = ext._build_prompt(msg, [])
        print(prompt)

    promises = ext.extract(msg, [])
    print(ext.cache["try_1"]["text"])
    print(json.dumps([asdict(p) for p in promises], ensure_ascii=False, indent=2))
    stats = ext.stats["try_1"]
    print(
        f"{len(promises)} promise(s), {stats['seconds']:.2f} s, "
        f"{stats['input_tokens']} input tokens, {stats['output_tokens']} output tokens"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
