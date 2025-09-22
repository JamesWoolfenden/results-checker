#!/usr/bin/env python3
"""
Results Base Participant Scraper
Extracts participant data from resultsbase.net and follows links to get detailed information
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import json
from urllib.parse import urljoin, urlparse
import re
import sys


class ParticipantScraper:
    def __init__(self, base_url="https://resultsbase.net"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.participants_data = []
        
    def get_page(self, url, delay=1):
        """Fetch a page with error handling and rate limiting"""
        try:
            time.sleep(delay)  # Be respectful to the server
            response = self.session.get(url)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def parse_participants_page(self, url):
        """Parse a single participants page and extract participant data"""
        response = self.get_page(url)
        if not response:
            return []
            
        soup = BeautifulSoup(response.content, 'html.parser')
        participants = []
        
        # Find all tables on the page - based on the test, there are 51 tables
        tables = soup.find_all('table')
        print(f"Found {len(tables)} tables on the page")
        
        if not tables:
            print(f"No tables found on {url}")
            return []
        
        # Process the first table which contains participant data
        main_table = tables[0]
        rows = main_table.find_all('tr')
        
        for row in rows:
            cells = row.find_all(['td', 'th'])
            if len(cells) >= 5:  # Expecting: bib_no, name, club, start_time, distance
                try:
                    bib_number = cells[0].get_text(strip=True)
                    name_cell = cells[1]
                    name = name_cell.get_text(strip=True)
                    club = cells[2].get_text(strip=True)
                    start_time = cells[3].get_text(strip=True)
                    distance = cells[4].get_text(strip=True)
                    
                    # Extract participant link if available
                    participant_link = None
                    link_element = name_cell.find('a')
                    if link_element and link_element.get('href'):
                        participant_link = urljoin(self.base_url, link_element.get('href'))
                    
                    # Skip header rows or invalid data
                    if bib_number.isdigit() and name and name != 'Participant':
                        participant_data = {
                            'bib_number': int(bib_number),
                            'name': name,
                            'club': club if club else None,
                            'start_time': start_time if start_time != '-' else None,
                            'distance': distance,
                            'results_url': participant_link,
                            'detailed_info': {}
                        }
                        participants.append(participant_data)
                        
                except (ValueError, IndexError) as e:
                    continue  # Skip invalid rows
                    
        return participants
    
    def get_all_participants(self, event_url):
        """Get participants from all pages"""
        print(f"Starting to scrape participants from: {event_url}")
        
        # Get first page to determine pagination
        participants = self.parse_participants_page(event_url)
        all_participants = participants.copy()
        
        if not participants:
            print("No participants found on first page")
            return []
            
        print(f"Found {len(participants)} participants on page 1")
        
        # Check for pagination
        response = self.get_page(event_url)
        if response:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for pagination links
            pagination_links = soup.find_all('a', href=True)
            page_numbers = set()
            
            for link in pagination_links:
                href = link.get('href', '')
                text = link.get_text(strip=True)
                if 'page=' in href and text.isdigit():
                    try:
                        page_numbers.add(int(text))
                    except:
                        continue
            
            # Remove page 1 since we already have it
            page_numbers.discard(1)
            
            if page_numbers:
                print(f"Found additional pages: {sorted(page_numbers)}")
                
                for page_num in sorted(page_numbers):
                    page_url = f"{event_url}&page={page_num}"
                    print(f"Scraping page {page_num}...")
                    
                    page_participants = self.parse_participants_page(page_url)
                    if page_participants:
                        all_participants.extend(page_participants)
                        print(f"Found {len(page_participants)} participants on page {page_num}")
                    else:
                        print(f"No participants found on page {page_num}")
        
        print(f"Total participants found: {len(all_participants)}")
        return all_participants
    
    def get_participant_details(self, participant):
        """Get detailed information from a participant's results page"""
        if not participant.get('results_url'):
            return participant
            
        print(f"Getting details for {participant['name']} (Bib #{participant['bib_number']})")
        
        response = self.get_page(participant['results_url'])
        if not response:
            return participant
            
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract detailed information from the results page
        details = {}
        
        # Look for participant information
        details['name'] = participant['name']
        details['bib_number'] = participant['bib_number']
        
        # Find results tables
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            
            # Look for timing/results data
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    label = cells[0].get_text(strip=True).lower()
                    value = cells[1].get_text(strip=True)
                    
                    # Common result fields to extract
                    if any(keyword in label for keyword in ['time', 'position', 'place', 'rank', 'speed', 'pace']):
                        details[label] = value
        
        # Look for any other structured data
        info_divs = soup.find_all(['div', 'section'])
        for div in info_divs:
            if div.get('class'):
                class_name = ' '.join(div.get('class'))
                if any(keyword in class_name.lower() for keyword in ['result', 'time', 'info', 'detail']):
                    text = div.get_text(strip=True)
                    if text and len(text) < 200:  # Avoid very long text blocks
                        details[f'info_{class_name}'] = text
        
        participant['detailed_info'] = details
        return participant
    
    def scrape_all_data(self, event_url):
        """Main method to scrape all participant data and their details"""
        print("=" * 50)
        print("RESULTS BASE PARTICIPANT SCRAPER")
        print("=" * 50)
        
        # Get all participants
        self.participants_data = self.get_all_participants(event_url)
        
        if not self.participants_data:
            print("No participants found!")
            return
        
        print(f"\nFound {len(self.participants_data)} total participants")
        print("\nNow fetching detailed information for each participant...")
        
        # Get detailed info for each participant
        for i, participant in enumerate(self.participants_data, 1):
            print(f"Progress: {i}/{len(self.participants_data)}")
            self.participants_data[i-1] = self.get_participant_details(participant)
            
            # Add a longer delay every 10 requests to be respectful
            if i % 10 == 0:
                print("Taking a short break...")
                time.sleep(3)
        
        print("\nScraping completed!")
        return self.participants_data
    
    def save_data(self, filename_prefix="participants_data"):
        """Save the scraped data to files"""
        if not self.participants_data:
            print("No data to save!")
            return
        
        # Save as JSON (preserves all structure)
        json_filename = f"{filename_prefix}.json"
        with open(json_filename, 'w', encoding='utf-8') as f:
            json.dump(self.participants_data, f, indent=2, ensure_ascii=False)
        print(f"Saved detailed data to {json_filename}")
        
        # Save as CSV (flattened for easy viewing)
        csv_data = []
        for p in self.participants_data:
            row = {
                'bib_number': p['bib_number'],
                'name': p['name'],
                'club': p['club'],
                'start_time': p['start_time'],
                'distance': p['distance'],
                'results_url': p['results_url']
            }
            
            # Add some key details if available
            details = p.get('detailed_info', {})
            for key, value in details.items():
                if isinstance(value, str) and len(value) < 100:  # Only add simple string values
                    row[f'detail_{key}'] = value
            
            csv_data.append(row)
        
        df = pd.DataFrame(csv_data)
        csv_filename = f"{filename_prefix}.csv"
        df.to_csv(csv_filename, index=False)
        print(f"Saved summary data to {csv_filename}")


def main():
    # round=19928 - just long
    event_url = "https://resultsbase.net/event/7296/participants?"
    
    scraper = ParticipantScraper()
    scraper.scrape_all_data(event_url)
    scraper.save_data("ukce_new_forest_participants")


if __name__ == "__main__":
    main()