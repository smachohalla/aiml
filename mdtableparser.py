import pandas as pd
import io

# NOTE: This code assumes the output from pymupdf4llm is available as a string.
# To run this code locally, you would also need to install pandas: pip install pandas

def parse_markdown_table_to_dataframe(markdown_string: str) -> pd.DataFrame:
    """
    Parses a pipe-separated Markdown table string into a Pandas DataFrame.
    
    Args:
        markdown_string: The string containing the Markdown-formatted table.
        
    Returns:
        A Pandas DataFrame containing the structured table data.
    """
    # 1. Clean the Markdown String
    # Markdown tables often have leading/trailing spaces and an unnecessary 
    # separator line (e.g., |---|---|) that must be removed.
    
    lines = markdown_string.strip().split('\n')
    
    # Remove the separator line (usually the second line)
    # This line typically contains '|---|---' and can confuse the parser.
    data_lines = [line for line in lines if not all(c in ' |-:' for c in line)]
    
    # Rejoin the cleaned lines
    cleaned_markdown = "\n".join(data_lines)
    
    # Use StringIO to treat the string as a file
    data_file = io.StringIO(cleaned_markdown)
    
    # 2. Read into Pandas DataFrame
    # sep='|': Use the pipe as the separator.
    # engine='python': Required for multi-character separators, though helpful here.
    # skipinitialspace=True: Cleans up spaces after the pipe character.
    # index_col=0: Removes the initial empty column often created by leading '|'.
    df = pd.read_csv(
        data_file, 
        sep='|', 
        engine='python', 
        skipinitialspace=True,
        index_col=0
    )
    
    # 3. Final cleanup: Remove trailing unnamed column if present
    df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
    
    return df

# --- Mock Example ---

# This is a typical Markdown table output by pymupdf4llm:
mock_markdown_output = """
|Nameofsubstance|Identifier|Wt%|Classificationacc toGHS<br>.|Pictograms|
|---|---|---|---|---|
|Water|CAS No<br>7732-18-5||||
|Hydrogen peroxide|CAS No<br>7722-84-1<br>EC No<br>231-765-0<br>Index No<br>008-003-00-9||Ox. Liq. 1 / H271<br>Acute Tox. 4 / H302<br>Acute Tox. 4 / H332<br>Skin Corr. 1A / H314<br>Eye Dam. 1 / H318<br>STOT SE 3 / H335<br>Aquatic Chronic 3 / H412||
"""

print("--- RAW MARKDOWN TABLE INPUT ---")
print(mock_markdown_output)

try:
    # Process the mock data
    table_df = parse_markdown_table_to_dataframe(mock_markdown_output)

    print("\n--- PROCESSED PANDAS DATAFRAME ---")
    # Display the DataFrame
    print(table_df)
    
    # Example of "making sense" of the data: Get average age
    average_age = table_df['Age'].astype(int).mean()
    print(f"\nAverage Age of Employees: {average_age:.1f}")

except Exception as e:
    print(f"\nCould not run Pandas parsing example. Make sure you have Pandas installed: {e}")