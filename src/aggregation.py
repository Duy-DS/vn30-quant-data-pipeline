from pyspark.sql.functions import col
import pandas as pd

def aggregate_data(df):
    """
    Transforms clean data into a Wide-Format Pandas DataFrame for Markowitz Optimization.
    
    Args:
        df: Spark DataFrame with columns ['date', 'ticker', 'close'] (or similar).
        
    Returns:
        pd.DataFrame: Index=Date, Columns=Tickers, Values=Close Prices.
    """
    print("   [Aggregation] Transforming data to Wide Format (Member 3 Placeholder)...")
    
    # Selecting necessary columns
    # Note: Ensure these columns exist in the cleaned dataframe
    # If cleaning module output is different, this needs adjustment.
    # Assuming standard columns: 'time' (or 'date'), 'ticker', 'close'
    
    # Converting to Pandas for pivoting (Efficient for < 1M rows)
    # Check if 'time' or 'date' is the column name. 
    # Based on vnstock, it usually has 'time', 'ticker', 'close'
    
    # Using 'time' as date column.
    pdf = df.select("time", "ticker", "close").toPandas()
    
    # Pivot: Date as index, Ticker as columns, Close as values
    df_wide = pdf.pivot_table(index="time", columns="ticker", values="close")
    
    # Basic fillna for optimization stability (forward fill)
    df_wide = df_wide.fillna(method='ffill').fillna(method='bfill')
    
    print(f"   [Aggregation] Wide Matrix Shape: {df_wide.shape}")
    return df_wide