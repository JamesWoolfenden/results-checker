#!/usr/bin/env python3
"""
Quick test to understand the page structure
"""

import requests
from bs4 import BeautifulSoup

def test_page_structure():
    # round=19928 - just long
    url = "https://resultsbase.net/event/7296/participants?"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    
    soup = BeautifulSoup(response.content, 'html.parser')
    
    print("=== PAGE TITLE ===")
    print(soup.title.get_text() if soup.title else "No title found")
    
    print("\n=== LOOKING FOR TABLES ===")
    tables = soup.find_all('table')
    print(f"Found {len(tables)} tables")
    
    if tables:
        print("\n=== FIRST TABLE STRUCTURE ===")
        first_table = tables[0]
        rows = first_table.find_all('tr')
        print(f"Found {len(rows)} rows in first table")
        
        if rows:
            print("\n=== FIRST FEW ROWS ===")
            for i, row in enumerate(rows[:5]):
                cells = row.find_all(['td', 'th'])
                cell_texts = [cell.get_text(strip=True) for cell in cells]
                print(f"Row {i}: {cell_texts}")
                
                # Check for links in name column (usually column 1)
                if len(cells) > 1:
                    links = cells[1].find_all('a')
                    if links:
                        print(f"  -> Links in name cell: {[link.get('href') for link in links]}")
    
    print("\n=== LOOKING FOR PAGINATION ===")
    pagination_links = soup.find_all('a', href=True)
    page_links = []
    for link in pagination_links:
        href = link.get('href', '')
        text = link.get_text(strip=True)
        if 'page=' in href or text.isdigit():
            page_links.append((text, href))
    
    print(f"Found potential pagination links: {page_links[:10]}")

if __name__ == "__main__":
    test_page_structure()