from __future__ import annotations

import sys
from pathlib import Path

from streamlit.web import cli as stcli


def main() -> None:
    app_path = Path(__file__).with_name("signals_viewer_app.py")
    sys.argv = [
        "streamlit",
        "run",
        str(app_path),
        "--server.headless",
        "true",
    ]
    raise SystemExit(stcli.main())


if __name__ == "__main__":
    main()
