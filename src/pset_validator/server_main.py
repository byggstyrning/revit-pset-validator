"""Main entry point for PSET Validator MCP Server."""

import asyncio
import logging
from pset_validator.server import mcp


def setup_logging(log_level: str = "INFO") -> None:
    """
    Configure logging.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
    """
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


def main() -> None:
    """
    Main entry point for PSET Validator MCP Server.
    
    Runs the FastMCP server for PSET validation tools.
    """
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting PSET Validator MCP Server...")
    
    try:
        mcp.run()
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {str(e)}", exc_info=True)
        raise


if __name__ == "__main__":
    main()

