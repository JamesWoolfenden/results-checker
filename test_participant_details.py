#!/usr/bin/env python3
"""
Quick sample to test detailed participant data extraction
"""

import requests
from bs4 import BeautifulSoup
import json
from urllib.parse import urljoin

def test_participant_details():
    # Test with one participant URL
    base_url = "https://resultsbase.net"
    test_url = "https://resultsbase.net/event/7296/results/4218331"  # Aaron Lawrie
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    response = requests.get(test_url, headers=headers)
    response.raise_for_status()
    
    soup = BeautifulSoup(response.content, 'html.parser')
    
    print("=== PAGE TITLE ===")
    print(soup.title.get_text() if soup.title else "No title found")
    
    print("\n=== PARTICIPANT NAME ===")
    # Look for participant name
    h1_elements = soup.find_all('h1')
    for h1 in h1_elements:
        print(f"H1: {h1.get_text(strip=True)}")
    
    print("\n=== LOOKING FOR DATA TABLES ===")
    tables = soup.find_all('table')
    print(f"Found {len(tables)} tables")
    
    details = {}
    
    for i, table in enumerate(tables):
        print(f"\n--- TABLE {i+1} ---")
        rows = table.find_all('tr')
        print(f"Rows: {len(rows)}")
        
        for j, row in enumerate(rows[:5]):  # Show first 5 rows
            cells = row.find_all(['td', 'th'])
            cell_texts = [cell.get_text(strip=True) for cell in cells]
            print(f"  Row {j+1}: {cell_texts}")
            
            # Extract data
            if len(cells) >= 2:
                label = cells[0].get_text(strip=True).lower()
                value = cells[1].get_text(strip=True)
                if label and value and len(value) < 100:
                    details[label] = value
    
    print("\n=== EXTRACTED DETAILS ===")
    print(json.dumps(details, indent=2))
    
    print("\n=== LOOKING FOR OTHER INFO ===")
    # Look for divs with specific classes
    info_divs = soup.find_all('div')
    for div in info_divs:
        if div.get('class'):
            class_name = ' '.join(div.get('class'))
            if any(keyword in class_name.lower() for keyword in ['result', 'time', 'info', 'detail']):
                text = div.get_text(strip=True)
                if text and len(text) < 200:
                    print(f"Class '{class_name}': {text}")

if __name__ == "__main__":
    test_participant_details()