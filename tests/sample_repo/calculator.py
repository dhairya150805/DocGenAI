"""
Sample Test Repository - Calculator Module
===========================================
A simple calculator module for testing the documentation generator.
"""

from typing import Union, List
import math


class Calculator:
    """
    A simple calculator class that performs basic arithmetic operations.
    
    Attributes:
        history: List of previous calculations
        precision: Number of decimal places for results
    
    Example:
        >>> calc = Calculator()
        >>> calc.add(2, 3)
        5
        >>> calc.multiply(4, 5)
        20
    """
    
    def __init__(self, precision: int = 2):
        """
        Initialize the calculator.
        
        Args:
            precision: Number of decimal places for rounding results
        """
        self.history: List[str] = []
        self.precision = precision
    
    def add(self, a: Union[int, float], b: Union[int, float]) -> float:
        """
        Add two numbers.
        
        Args:
            a: First number
            b: Second number
            
        Returns:
            Sum of a and b
        """
        result = round(a + b, self.precision)
        self._log(f"{a} + {b} = {result}")
        return result
    
    def subtract(self, a: Union[int, float], b: Union[int, float]) -> float:
        """
        Subtract b from a.
        
        Args:
            a: First number
            b: Number to subtract
            
        Returns:
            Difference of a and b
        """
        result = round(a - b, self.precision)
        self._log(f"{a} - {b} = {result}")
        return result
    
    def multiply(self, a: Union[int, float], b: Union[int, float]) -> float:
        """
        Multiply two numbers.
        
        Args:
            a: First number
            b: Second number
            
        Returns:
            Product of a and b
        """
        result = round(a * b, self.precision)
        self._log(f"{a} * {b} = {result}")
        return result
    
    def divide(self, a: Union[int, float], b: Union[int, float]) -> float:
        """
        Divide a by b.
        
        Args:
            a: Dividend
            b: Divisor
            
        Returns:
            Quotient of a and b
            
        Raises:
            ValueError: If b is zero
        """
        if b == 0:
            raise ValueError("Cannot divide by zero")
        
        result = round(a / b, self.precision)
        self._log(f"{a} / {b} = {result}")
        return result
    
    def power(self, base: Union[int, float], exponent: Union[int, float]) -> float:
        """
        Raise base to the power of exponent.
        
        Args:
            base: The base number
            exponent: The exponent
            
        Returns:
            base raised to the power of exponent
        """
        result = round(math.pow(base, exponent), self.precision)
        self._log(f"{base} ^ {exponent} = {result}")
        return result
    
    def sqrt(self, n: Union[int, float]) -> float:
        """
        Calculate the square root of a number.
        
        Args:
            n: The number
            
        Returns:
            Square root of n
            
        Raises:
            ValueError: If n is negative
        """
        if n < 0:
            raise ValueError("Cannot calculate square root of negative number")
        
        result = round(math.sqrt(n), self.precision)
        self._log(f"sqrt({n}) = {result}")
        return result
    
    def _log(self, operation: str) -> None:
        """Log an operation to history."""
        self.history.append(operation)
    
    def get_history(self) -> List[str]:
        """
        Get calculation history.
        
        Returns:
            List of previous calculations
        """
        return self.history.copy()
    
    def clear_history(self) -> None:
        """Clear the calculation history."""
        self.history = []


class ScientificCalculator(Calculator):
    """
    Extended calculator with scientific functions.
    
    Inherits from Calculator and adds trigonometric and logarithmic functions.
    """
    
    def sin(self, angle: float, degrees: bool = True) -> float:
        """
        Calculate sine of an angle.
        
        Args:
            angle: The angle value
            degrees: If True, angle is in degrees; if False, radians
            
        Returns:
            Sine of the angle
        """
        if degrees:
            angle = math.radians(angle)
        result = round(math.sin(angle), self.precision)
        self._log(f"sin({angle}) = {result}")
        return result
    
    def cos(self, angle: float, degrees: bool = True) -> float:
        """
        Calculate cosine of an angle.
        
        Args:
            angle: The angle value
            degrees: If True, angle is in degrees; if False, radians
            
        Returns:
            Cosine of the angle
        """
        if degrees:
            angle = math.radians(angle)
        result = round(math.cos(angle), self.precision)
        self._log(f"cos({angle}) = {result}")
        return result
    
    def log(self, n: float, base: float = 10) -> float:
        """
        Calculate logarithm.
        
        Args:
            n: The number
            base: Logarithm base (default: 10)
            
        Returns:
            Logarithm of n to the given base
        """
        if n <= 0:
            raise ValueError("Logarithm undefined for non-positive numbers")
        
        result = round(math.log(n, base), self.precision)
        self._log(f"log_{base}({n}) = {result}")
        return result


def factorial(n: int) -> int:
    """
    Calculate factorial of a non-negative integer.
    
    Args:
        n: Non-negative integer
        
    Returns:
        n! (factorial of n)
        
    Raises:
        ValueError: If n is negative
    """
    if n < 0:
        raise ValueError("Factorial not defined for negative numbers")
    if n <= 1:
        return 1
    return n * factorial(n - 1)


def fibonacci(n: int) -> List[int]:
    """
    Generate Fibonacci sequence up to n terms.
    
    Args:
        n: Number of terms to generate
        
    Returns:
        List containing first n Fibonacci numbers
    """
    if n <= 0:
        return []
    if n == 1:
        return [0]
    
    sequence = [0, 1]
    while len(sequence) < n:
        sequence.append(sequence[-1] + sequence[-2])
    
    return sequence


if __name__ == "__main__":
    # Demo usage
    calc = Calculator()
    print(f"2 + 3 = {calc.add(2, 3)}")
    print(f"10 - 4 = {calc.subtract(10, 4)}")
    print(f"5 * 6 = {calc.multiply(5, 6)}")
    print(f"20 / 4 = {calc.divide(20, 4)}")
    print(f"History: {calc.get_history()}")
    
    sci_calc = ScientificCalculator()
    print(f"sin(30°) = {sci_calc.sin(30)}")
    print(f"5! = {factorial(5)}")
    print(f"Fibonacci(10) = {fibonacci(10)}")
