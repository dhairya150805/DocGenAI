"""
Sample Test Repository - Utilities Module
==========================================
Common utility functions for the sample repository.
"""

import re
import hashlib
from typing import Any, List, Optional, TypeVar
from functools import wraps
import time
import logging

T = TypeVar('T')

logger = logging.getLogger(__name__)


def timer(func):
    """
    Decorator to measure function execution time.
    
    Example:
        @timer
        def slow_function():
            time.sleep(1)
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        logger.info(f"{func.__name__} executed in {end - start:.4f} seconds")
        return result
    return wrapper


def retry(max_attempts: int = 3, delay: float = 1.0):
    """
    Decorator for retrying failed function calls.
    
    Args:
        max_attempts: Maximum number of retry attempts
        delay: Delay between retries in seconds
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        time.sleep(delay)
            raise last_exception
        return wrapper
    return decorator


def validate_email(email: str) -> bool:
    """
    Validate email address format.
    
    Args:
        email: Email address to validate
        
    Returns:
        True if valid email format
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def hash_string(text: str, algorithm: str = 'sha256') -> str:
    """
    Generate hash of a string.
    
    Args:
        text: String to hash
        algorithm: Hash algorithm ('md5', 'sha256', 'sha512')
        
    Returns:
        Hexadecimal hash string
    """
    hasher = hashlib.new(algorithm)
    hasher.update(text.encode('utf-8'))
    return hasher.hexdigest()


def chunk_list(lst: List[T], chunk_size: int) -> List[List[T]]:
    """
    Split a list into chunks of specified size.
    
    Args:
        lst: List to chunk
        chunk_size: Size of each chunk
        
    Returns:
        List of chunks
    """
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def flatten_list(nested: List[List[T]]) -> List[T]:
    """
    Flatten a nested list.
    
    Args:
        nested: Nested list
        
    Returns:
        Flattened list
    """
    return [item for sublist in nested for item in sublist]


def safe_get(dictionary: dict, *keys, default: Any = None) -> Any:
    """
    Safely get nested dictionary value.
    
    Args:
        dictionary: Dictionary to search
        *keys: Key path
        default: Default value if not found
        
    Returns:
        Value at key path or default
    """
    result = dictionary
    for key in keys:
        if isinstance(result, dict):
            result = result.get(key)
        else:
            return default
        if result is None:
            return default
    return result


def truncate_string(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate string to maximum length.
    
    Args:
        text: String to truncate
        max_length: Maximum length
        suffix: Suffix to add when truncated
        
    Returns:
        Truncated string
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


class Singleton:
    """
    Singleton base class.
    
    Ensures only one instance of the class exists.
    
    Example:
        class Config(Singleton):
            pass
        
        c1 = Config()
        c2 = Config()
        assert c1 is c2
    """
    _instance = None
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance


class EventEmitter:
    """
    Simple event emitter for pub/sub pattern.
    
    Example:
        emitter = EventEmitter()
        emitter.on('data', lambda x: print(x))
        emitter.emit('data', 'Hello!')
    """
    
    def __init__(self):
        self._listeners = {}
    
    def on(self, event: str, callback):
        """Register event listener."""
        if event not in self._listeners:
            self._listeners[event] = []
        self._listeners[event].append(callback)
    
    def off(self, event: str, callback):
        """Remove event listener."""
        if event in self._listeners:
            self._listeners[event].remove(callback)
    
    def emit(self, event: str, *args, **kwargs):
        """Emit event to all listeners."""
        if event in self._listeners:
            for callback in self._listeners[event]:
                callback(*args, **kwargs)
