import sys

from ui.app import run_app


if __name__ == "__main__":
    if len(sys.argv) > 1:
        from cli import run_cli
        run_cli()
    else:
        run_app()

