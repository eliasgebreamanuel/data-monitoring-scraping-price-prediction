import logging
import sys

def get_logger(module_name: str):
    """
    Standardized logger function to be used across all microservice files.
    """
    logger = logging.getLogger(module_name)
    
    # Only add handlers if they don't exist to avoid duplicate logs
    if not logger.hasHandlers():
        logger.setLevel(logging.INFO)
        
        # Create console handler
        handler = logging.StreamHandler(sys.stdout)
        
        # Example: 2026-05-05 12:00:00 - [INFO] - routes.endpoints - Message
        formatter = logging.Formatter(
            '%(asctime)s - [%(levelname)s] - %(name)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
    return logger