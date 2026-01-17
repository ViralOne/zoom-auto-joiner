"""Main entry point for running zoom_joiner as a module.

This allows the package to be run with: python -m zoom_joiner
"""

import sys
from .cli import main
from .logger import get_logger


def run():
    """
    Run the application with exception handling.
    
    This wrapper catches any uncaught exceptions and logs them
    before exiting gracefully.
    """
    logger = get_logger()
    
    try:
        main()
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        logger.info("Application interrupted by user")
        sys.exit(0)
    except Exception as e:
        # Log any uncaught exceptions
        logger.error(f"Uncaught exception: {e}", exc_info=True)
        print(f"\nAn unexpected error occurred. Check logs for details.", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    run()
