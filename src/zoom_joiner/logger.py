"""Logging configuration for Zoom Meeting Auto-Joiner."""

import logging
import os
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path


def setup_logger(name: str = "zoom_joiner") -> logging.Logger:
    """
    Configure and return a logger instance.
    
    Logs are written to ~/.zoom-joiner/logs.txt with rotation every day,
    keeping the last 7 days of logs.
    
    Args:
        name: Logger name (default: "zoom_joiner")
        
    Returns:
        Configured logger instance
    """
    # Create logger
    logger = logging.getLogger(name)
    
    # Only configure if not already configured
    if logger.handlers:
        return logger
    
    logger.setLevel(logging.INFO)
    
    # Create log directory
    log_dir = Path.home() / ".zoom-joiner"
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = log_dir / "logs.txt"
    
    # Create rotating file handler (rotates daily, keeps 7 days)
    file_handler = TimedRotatingFileHandler(
        filename=str(log_file),
        when='midnight',
        interval=1,
        backupCount=7,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.INFO)
    
    # Create console handler for errors
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Add handlers to logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


def get_logger(name: str = "zoom_joiner") -> logging.Logger:
    """
    Get or create a logger instance.
    
    Args:
        name: Logger name (default: "zoom_joiner")
        
    Returns:
        Logger instance
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        return setup_logger(name)
    return logger
