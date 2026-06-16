"""
Sample Test Repository - Data Processor Module
===============================================
A data processing module for testing the documentation generator.
"""

import json
import csv
from typing import List, Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime


@dataclass
class DataRecord:
    """
    Represents a single data record.
    
    Attributes:
        id: Unique identifier
        name: Record name
        value: Numeric value
        timestamp: Creation timestamp
        metadata: Additional metadata
    """
    id: int
    name: str
    value: float
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None


class DataProcessor:
    """
    Processes and transforms data records.
    
    Supports loading from CSV/JSON, filtering, transforming, and exporting data.
    
    Attributes:
        records: List of data records
        source_file: Path to source file
    
    Example:
        >>> processor = DataProcessor()
        >>> processor.load_csv("data.csv")
        >>> filtered = processor.filter(lambda r: r.value > 100)
        >>> processor.export_json("output.json")
    """
    
    def __init__(self):
        """Initialize empty data processor."""
        self.records: List[DataRecord] = []
        self.source_file: Optional[str] = None
    
    def load_csv(self, filepath: str) -> int:
        """
        Load data from CSV file.
        
        Args:
            filepath: Path to CSV file
            
        Returns:
            Number of records loaded
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If CSV format is invalid
        """
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {filepath}")
        
        self.records = []
        self.source_file = filepath
        
        with open(path, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                record = DataRecord(
                    id=i,
                    name=row.get('name', f'record_{i}'),
                    value=float(row.get('value', 0)),
                    timestamp=datetime.now(),
                    metadata=dict(row)
                )
                self.records.append(record)
        
        return len(self.records)
    
    def load_json(self, filepath: str) -> int:
        """
        Load data from JSON file.
        
        Args:
            filepath: Path to JSON file
            
        Returns:
            Number of records loaded
        """
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {filepath}")
        
        self.records = []
        self.source_file = filepath
        
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if isinstance(data, list):
            for i, item in enumerate(data):
                record = DataRecord(
                    id=item.get('id', i),
                    name=item.get('name', f'record_{i}'),
                    value=float(item.get('value', 0)),
                    timestamp=datetime.fromisoformat(item.get('timestamp', datetime.now().isoformat())),
                    metadata=item.get('metadata')
                )
                self.records.append(record)
        
        return len(self.records)
    
    def filter(self, predicate) -> 'DataProcessor':
        """
        Filter records based on a predicate function.
        
        Args:
            predicate: Function that takes DataRecord and returns bool
            
        Returns:
            New DataProcessor with filtered records
        """
        new_processor = DataProcessor()
        new_processor.records = [r for r in self.records if predicate(r)]
        new_processor.source_file = self.source_file
        return new_processor
    
    def transform(self, transformer) -> 'DataProcessor':
        """
        Transform records using a transformer function.
        
        Args:
            transformer: Function that takes DataRecord and returns DataRecord
            
        Returns:
            New DataProcessor with transformed records
        """
        new_processor = DataProcessor()
        new_processor.records = [transformer(r) for r in self.records]
        new_processor.source_file = self.source_file
        return new_processor
    
    def aggregate(self) -> Dict[str, Any]:
        """
        Calculate aggregate statistics.
        
        Returns:
            Dictionary with count, sum, avg, min, max values
        """
        if not self.records:
            return {'count': 0, 'sum': 0, 'avg': 0, 'min': 0, 'max': 0}
        
        values = [r.value for r in self.records]
        return {
            'count': len(values),
            'sum': sum(values),
            'avg': sum(values) / len(values),
            'min': min(values),
            'max': max(values)
        }
    
    def sort(self, key: str = 'value', reverse: bool = False) -> 'DataProcessor':
        """
        Sort records by a field.
        
        Args:
            key: Field to sort by ('id', 'name', 'value', 'timestamp')
            reverse: If True, sort in descending order
            
        Returns:
            New DataProcessor with sorted records
        """
        new_processor = DataProcessor()
        new_processor.records = sorted(
            self.records,
            key=lambda r: getattr(r, key),
            reverse=reverse
        )
        new_processor.source_file = self.source_file
        return new_processor
    
    def export_json(self, filepath: str) -> int:
        """
        Export records to JSON file.
        
        Args:
            filepath: Output file path
            
        Returns:
            Number of records exported
        """
        data = []
        for record in self.records:
            data.append({
                'id': record.id,
                'name': record.name,
                'value': record.value,
                'timestamp': record.timestamp.isoformat(),
                'metadata': record.metadata
            })
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        return len(data)
    
    def export_csv(self, filepath: str) -> int:
        """
        Export records to CSV file.
        
        Args:
            filepath: Output file path
            
        Returns:
            Number of records exported
        """
        if not self.records:
            return 0
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'name', 'value', 'timestamp'])
            for record in self.records:
                writer.writerow([
                    record.id, record.name, record.value,
                    record.timestamp.isoformat()
                ])
        
        return len(self.records)
    
    def __len__(self) -> int:
        """Return number of records."""
        return len(self.records)
    
    def __iter__(self):
        """Iterate over records."""
        return iter(self.records)


def process_batch(files: List[str], output_dir: str) -> Dict[str, int]:
    """
    Process multiple files in batch.
    
    Args:
        files: List of input file paths
        output_dir: Directory for output files
        
    Returns:
        Dictionary mapping input files to record counts
    """
    results = {}
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    for filepath in files:
        processor = DataProcessor()
        
        if filepath.endswith('.csv'):
            count = processor.load_csv(filepath)
        elif filepath.endswith('.json'):
            count = processor.load_json(filepath)
        else:
            continue
        
        results[filepath] = count
        
        # Export processed data
        output_file = output_path / f"processed_{Path(filepath).stem}.json"
        processor.export_json(str(output_file))
    
    return results


if __name__ == "__main__":
    # Demo usage
    processor = DataProcessor()
    
    # Create sample data
    for i in range(10):
        record = DataRecord(
            id=i,
            name=f"Record {i}",
            value=i * 10.5,
            timestamp=datetime.now()
        )
        processor.records.append(record)
    
    print(f"Total records: {len(processor)}")
    print(f"Aggregates: {processor.aggregate()}")
    
    # Filter and transform
    high_value = processor.filter(lambda r: r.value > 50)
    print(f"High value records: {len(high_value)}")
