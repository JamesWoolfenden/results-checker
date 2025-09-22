#!/usr/bin/env python3
"""
Investigate pagination structure
"""

import requests
from bs4 import BeautifulSoup
import re

def investigate_pagination():
    # round=19928 if only longf wanted
    url = "https://resultsbase.net/event/7296/participants?"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    
    soup = BeautifulSoup(response.content, 'html.parser')
    
    print("=== PAGINATION INVESTIGATION ===")
    
    # Look for all links with 'page=' in them
    print("\n1. All links containing 'page=':")
    page_links = soup.find_all('a', href=True)
    found_pages = set()
    
    for link in page_links:
        href = link.get('href', '')
        text = link.get_text(strip=True)
        
        if 'page=' in href:
            print(f"  Link text: '{text}' -> {href}")
            
            # Extract page number from URL
            page_match = re.search(r'page=(\d+)', href)
            if page_match:
                found_pages.add(int(page_match.group(1)))
    
    print(f"\n2. Page numbers found in URLs: {sorted(found_pages)}")
    
    # Look for numbered links (common pagination pattern)
    print("\n3. All numeric links (potential page numbers):")
    numeric_links = soup.find_all('a', string=re.compile(r'^\d+$'))
    for link in numeric_links:
        text = link.get_text(strip=True)
        href = link.get('href', '')
        print(f"  Number: '{text}' -> {href}")
        if text.isdigit():
            found_pages.add(int(text))
    
    print(f"\n4. All page numbers detected: {sorted(found_pages)}")
    
    # Look for pagination container/nav elements
    print("\n5. Looking for pagination containers:")
    
    # Common pagination container classes/elements
    pagination_selectors = [
        'nav',
        '.pagination', 
        '.pager',
        '.page-nav',
        '[class*="page"]',
        '[class*="pag"]'
    ]
    
    for selector in pagination_selectors:
        elements = soup.select(selector)
        if elements:
            print(f"  Found elements with selector '{selector}':")
            for elem in elements:
                print(f"    Classes: {elem.get('class', [])}")
                print(f"    Text: {elem.get_text(strip=True)[:100]}")
                
                # Look for links within this element
                inner_links = elem.find_all('a')
                for inner_link in inner_links:
                    link_text = inner_link.get_text(strip=True)
                    link_href = inner_link.get('href', '')
                    print(f"      -> '{link_text}': {link_href}")
    
    # Check if there are "..." or "»" indicators suggesting more pages
    print("\n6. Looking for pagination indicators:")
    for link in page_links:
        text = link.get_text(strip=True)
        if text in ['...', '»', '>', 'Next', 'More']:
            print(f"  Found indicator: '{text}' -> {link.get('href', '')}")
    
    # Let's also check what happens if we manually try some page numbers
    print("\n7. Testing sequential page access:")
    test_pages = [4, 5, 6, 7, 8, 9, 10]
    
    for page_num in test_pages:
        test_url = f"{url}&page={page_num}"
        try:
            test_response = requests.get(test_url, headers=headers, timeout=10)
            if test_response.status_code == 200:
                test_soup = BeautifulSoup(test_response.content, 'html.parser')
                tables = test_soup.find_all('table')
                if tables and len(tables) > 0:
                    rows = tables[0].find_all('tr')
                    participant_count = 0
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        if len(cells) >= 5:
                            bib = cells[0].get_text(strip=True)
                            if bib.isdigit():
                                participant_count += 1
                    print(f"  Page {page_num}: {participant_count} participants found")
                else:
                    print(f"  Page {page_num}: No data tables found")
            else:
                print(f"  Page {page_num}: HTTP {test_response.status_code}")
        except Exception as e:
            print(f"  Page {page_num}: Error - {e}")

if __name__ == "__main__":
    investigate_pagination()