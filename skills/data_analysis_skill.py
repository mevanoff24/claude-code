"""Data analysis skill for working with structured data."""

from skills.skill_types import Skill, SkillMetadata, SkillCategory

DATA_ANALYSIS_SKILL = Skill(
    metadata=SkillMetadata(
        name="data_analysis",
        description="Comprehensive data analysis with pandas, statistics, and visualization guidance",
        category=SkillCategory.DATA,
        version="1.0.0",
        tags=["data", "analysis", "pandas", "statistics"]
    ),
    guidelines="""
When analyzing data:

1. **Data Loading**
   - Check file format and size before loading
   - Use appropriate parsers (CSV, JSON, Excel)
   - Specify data types to avoid inference issues
   - Handle missing values explicitly

2. **Data Exploration**
   - Always start with `.head()`, `.info()`, `.describe()`
   - Check for null values: `.isnull().sum()`
   - Understand data types and distributions
   - Look for outliers and anomalies

3. **Data Cleaning**
   - Handle missing data (drop, fill, or interpolate)
   - Remove duplicates when appropriate
   - Standardize formats (dates, strings, numbers)
   - Validate data constraints

4. **Analysis Best Practices**
   - Use vectorized operations over loops
   - Chain operations for clarity
   - Comment complex transformations
   - Validate intermediate results
""",
    best_practices=[
        "Load with explicit types: `pd.read_csv('file.csv', dtype={'id': str})`",
        "Check data quality first: `df.info()`, `df.isnull().sum()`",
        "Use method chaining: `df.dropna().groupby('category').mean()`",
        "Vectorize operations: `df['total'] = df['price'] * df['quantity']`",
        "Handle dates properly: `pd.to_datetime(df['date'])`",
        "Use `.loc[]` and `.iloc[]` for selections",
        "Save intermediate results for debugging",
        "Document assumptions in comments",
        "Validate transformations with `.shape`, `.head()`",
        "Use `.copy()` to avoid SettingWithCopyWarning"
    ],
    common_pitfalls=[
        "Not handling missing values: Always check `.isnull()`",
        "Chained assignment: Use `.loc[]` to avoid warnings",
        "Mixing column access methods: Be consistent with `[]` vs `.`",
        "Not specifying data types: Can cause memory issues",
        "Iterating rows: Use vectorized operations instead",
        "Modifying while iterating: Create copy first",
        "Not checking dtypes: String numbers won't calculate",
        "Assuming clean data: Always validate first",
        "Not handling duplicates: Use `.duplicated()` to check",
        "Ignoring index: Reset or handle properly"
    ],
    examples=[
        """
```python
# Good: Complete data analysis workflow
import pandas as pd
from pathlib import Path

def analyze_sales_data(file_path: str) -> dict:
    '''Analyze sales data and return summary statistics.
    
    Args:
        file_path: Path to CSV file with sales data
        
    Returns:
        Dictionary with analysis results
    '''
    # Load data with explicit types
    df = pd.read_csv(
        file_path,
        dtype={'product_id': str, 'quantity': int},
        parse_dates=['date']
    )
    
    # Data quality check
    print(f"Loaded {len(df)} records")
    print(f"Missing values:\\n{df.isnull().sum()}")
    
    # Clean data
    df = df.dropna(subset=['quantity', 'price'])
    df = df[df['quantity'] > 0]  # Remove invalid quantities
    
    # Calculate metrics
    df['total'] = df['quantity'] * df['price']
    
    # Aggregations
    summary = {
        'total_sales': df['total'].sum(),
        'avg_order_value': df['total'].mean(),
        'top_products': df.groupby('product_id')['total'].sum().nlargest(5).to_dict(),
        'sales_by_date': df.groupby(df['date'].dt.date)['total'].sum().to_dict()
    }
    
    return summary
```
""",
        """
```python
# Good: Data cleaning with validation
def clean_customer_data(df: pd.DataFrame) -> pd.DataFrame:
    '''Clean and validate customer data.
    
    Args:
        df: Raw customer DataFrame
        
    Returns:
        Cleaned DataFrame
    '''
    print(f"Initial shape: {df.shape}")
    
    # Make a copy to avoid modifying original
    cleaned = df.copy()
    
    # Remove duplicates
    cleaned = cleaned.drop_duplicates(subset=['email'], keep='first')
    print(f"After dedup: {cleaned.shape}")
    
    # Handle missing values
    cleaned['phone'] = cleaned['phone'].fillna('Unknown')
    cleaned = cleaned.dropna(subset=['email', 'name'])
    
    # Standardize formats
    cleaned['email'] = cleaned['email'].str.lower().str.strip()
    cleaned['name'] = cleaned['name'].str.title()
    
    # Validate email format (simple check)
    valid_emails = cleaned['email'].str.contains('@', na=False)
    cleaned = cleaned[valid_emails]
    
    print(f"Final shape: {cleaned.shape}")
    print(f"Removed {len(df) - len(cleaned)} invalid records")
    
    return cleaned
```
"""
    ],
    tools_required=["read_file", "write_file", "bash"]
)
