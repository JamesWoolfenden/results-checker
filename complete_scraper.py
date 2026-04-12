#!/usr/bin/env python3
"""
Complete scraper that dynamically detects and gets ALL participants from all pages
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import json
from urllib.parse import urljoin
import os
import argparse


class CompleteParticipantScraper:
    def __init__(self, base_url="https://resultsbase.net"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.participants_data = []
        
    def get_page(self, url, delay=1, retries=3):
        """Fetch a page with error handling, rate limiting, and retries"""
        for attempt in range(retries):
            try:
                time.sleep(delay)
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response
            except requests.RequestException as e:
                print(f"Attempt {attempt + 1} failed for {url}: {e}")
                if attempt < retries - 1:
                    time.sleep(delay * 2)
                else:
                    print(f"Failed to fetch {url} after {retries} attempts")
                    return None
    
    def parse_participants_page(self, url):
        """Parse a single participants page and extract participant data"""
        response = self.get_page(url)
        if not response:
            return []
            
        soup = BeautifulSoup(response.content, 'html.parser')
        participants = []
        
        # Find all tables on the page
        tables = soup.find_all('table')
        
        if not tables:
            print(f"No tables found on {url}")
            return []
        
        # Process the first table which contains participant data
        main_table = tables[0]
        rows = main_table.find_all('tr')
        
        for row in rows:
            cells = row.find_all(['td', 'th'])
            # Skip rows with less than 4 cells or where the first cell isn't a digit (bib number)
            if len(cells) < 4 or not cells[0].get_text(strip=True).isdigit():
                continue
                
            try:
                bib_number = cells[0].get_text(strip=True)
                name_cell = cells[1]
                name = name_cell.get_text(strip=True)
                club = cells[2].get_text(strip=True) if len(cells) > 2 else None
                distance = cells[3].get_text(strip=True) if len(cells) > 3 else None
                
                # Extract participant link
                participant_link = None
                link_element = name_cell.find('a')
                if link_element and link_element.get('href'):
                    participant_link = urljoin(self.base_url, link_element.get('href'))
                
                # Skip invalid data
                if bib_number.isdigit() and name and name != 'Participant':
                    participant_data = {
                        'bib_number': int(bib_number),
                        'name': name,
                        'club': club if club else None,
                        'start_time': None,  # Not available in this format
                        'distance': distance,
                        'results_url': participant_link,
                        'detailed_info': {}
                    }
                    participants.append(participant_data)
                    
            except (ValueError, IndexError) as e:
                continue
                    
        return participants
    
    def get_all_participants(self, base_event_url):
        """Get participants from ALL pages using dynamic detection"""
        print(f"Starting to scrape participants from: {base_event_url}")
        
        # Get first page and detect pagination
        participants = self.parse_participants_page(base_event_url)
        all_participants = participants.copy()
        
        if not participants:
            print("No participants found on first page")
            return []
            
        print(f"Found {len(participants)} participants on page 1")
        
        # Detect pagination dynamically
        response = self.get_page(base_event_url)
        if response:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for pagination links to get the range
            pagination_links = soup.find_all('a', href=True)
            page_numbers = set()
            max_page = 1
            
            for link in pagination_links:
                href = link.get('href', '')
                text = link.get_text(strip=True)
                if 'page=' in href and text.isdigit():
                    try:
                        page_num = int(text)
                        page_numbers.add(page_num)
                        max_page = max(max_page, page_num)
                    except:
                        continue
            
            # If we see "..." in pagination, assume sequential pages exist up to max
            # Try different selectors for pagination
            pagination_text = soup.find('div', class_='pagination') or soup.find('nav') or soup.find(class_='pagination')
            
            # Also search for any element containing "..."
            ellipsis_found = False
            if pagination_text and '...' in pagination_text.get_text():
                ellipsis_found = True
            else:
                # Search more broadly for "..." in the page
                for element in soup.find_all(text=True):
                    if '...' in element.strip():
                        parent = element.parent
                        if parent and any(cls in str(parent.get('class', [])).lower() for cls in ['pagination', 'pag', 'nav']):
                            ellipsis_found = True
                            break
            
            if ellipsis_found:
                print(f"Found pagination with '...', assuming pages 1 to {max_page} exist")
                for i in range(2, max_page + 1):  # Start from 2 since we have page 1
                    page_numbers.add(i)
            else:
                print(f"No '...' found in pagination. Max page detected: {max_page}")
                print(f"Pagination text: {pagination_text.get_text() if pagination_text else 'None'}")
                # Even without "...", if max_page > 3, likely there are hidden pages
                if max_page > 5:  # Conservative threshold
                    print(f"Max page ({max_page}) suggests hidden pages. Adding all pages 1-{max_page}")
                    for i in range(2, max_page + 1):
                        page_numbers.add(i)
            
            # Remove page 1 since we already have it
            page_numbers.discard(1)
            
            if page_numbers:
                print(f"Found additional pages: {sorted(page_numbers)}")
                
                for page_num in sorted(page_numbers):
                    page_url = f"{base_event_url}&page={page_num}"
                    print(f"Scraping page {page_num}...")
                    
                    page_participants = self.parse_participants_page(page_url)
                    if page_participants:
                        all_participants.extend(page_participants)
                        print(f"Found {len(page_participants)} participants on page {page_num}")
                    else:
                        print(f"No participants found on page {page_num}")
            else:
                print("No additional pages found - single page event")
        
        print(f"Total participants found: {len(all_participants)}")
        return all_participants
    
    def get_participant_details(self, participant):
        """Get detailed information from a participant's results page"""
        if not participant.get('results_url'):
            return participant
            
        response = self.get_page(participant['results_url'], delay=1)
        if not response:
            return participant
            
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract detailed information
        details = {
            'name': participant['name'],
            'bib_number': participant['bib_number']
        }
        
        # Find all tables and extract key performance data
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    label = cells[0].get_text(strip=True).lower()
                    value = cells[1].get_text(strip=True)
                    
                    # Extract key performance metrics
                    if label and value and len(value) < 50:
                        details[label] = value
        
        # Look for gender information (usually in the last table)
        if tables:
            last_table = tables[-1]
            gender_rows = last_table.find_all('tr')
            for row in gender_rows:
                cells = row.find_all(['td', 'th'])
                for cell in cells:
                    text = cell.get_text(strip=True)
                    if text in ['Male', 'Female']:
                        details['gender'] = text
                        break
        
        participant['detailed_info'] = details
        return participant
    
    def save_progress(self, filename="complete_progress_participants.json"):
        """Save current progress to file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.participants_data, f, indent=2, ensure_ascii=False)
    
    def load_progress(self, filename="complete_progress_participants.json"):
        """Load progress from file"""
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                self.participants_data = json.load(f)
                return True
        return False
    
    def scrape_complete_data(self, event_url, sample_only=False):
        """Scrape ALL participant data"""
        print("=" * 60)
        print("COMPLETE RESULTS BASE PARTICIPANT SCRAPER")
        print("=" * 60)
        
        # Get all participants from all pages
        self.participants_data = self.get_all_participants(event_url)
        
        if not self.participants_data:
            print("No participants found!")
            return
        
        # Save participant list first
        self.save_progress()
        
        print(f"\nTotal participants to process: {len(self.participants_data)}")
        
        if sample_only:
            print("\nSample mode: Getting details for first 10 participants only...")
            sample_size = min(10, len(self.participants_data))
            participants_to_process = self.participants_data[:sample_size]
        else:
            print("\nFull mode: Getting detailed information for ALL participants...")
            participants_to_process = self.participants_data
        
        # Get detailed info
        for i, participant in enumerate(participants_to_process, 1):
            print(f"Progress: {i}/{len(participants_to_process)} - {participant['name']} (Bib #{participant['bib_number']})")
            
            try:
                # Find the participant in the main list and update it
                for j, p in enumerate(self.participants_data):
                    if p['bib_number'] == participant['bib_number']:
                        self.participants_data[j] = self.get_participant_details(participant)
                        break
                
                # Save progress every 10 participants
                if i % 10 == 0:
                    self.save_progress()
                    print("  -> Progress saved")
                    print("  -> Taking a short break...")
                    time.sleep(3)
                    
            except KeyboardInterrupt:
                print(f"\nInterrupted at participant {i}. Saving progress...")
                self.save_progress()
                break
            except Exception as e:
                print(f"Error processing {participant['name']}: {e}")
                continue
        
        # Final save
        self.save_progress()
        print("\nScraping completed!")
        return self.participants_data
    
    def save_final_data(self, filename_prefix="complete_participants"):
        """Save the final scraped data to files"""
        if not self.participants_data:
            print("No data to save!")
            return
        
        # Save as JSON
        json_filename = f"{filename_prefix}.json"
        with open(json_filename, 'w', encoding='utf-8') as f:
            json.dump(self.participants_data, f, indent=2, ensure_ascii=False)
        print(f"Saved detailed data to {json_filename}")
        
        # Save as CSV
        csv_data = []
        for p in self.participants_data:
            details = p.get('detailed_info', {})
            row = {
                'bib_number': p['bib_number'],
                'name': p['name'],
                'club': p['club'],
                'start_time_scheduled': p['start_time'],
                'distance_category': p['distance'],
                'results_url': p['results_url'],
                'distance_km': details.get('distance', ''),
                'chip_time': details.get('chip time', ''),
                'finish_time': details.get('finish time', ''),
                'start_time_actual': details.get('start time', ''),
                'end_time': details.get('end time', ''),
                'speed_kmh': details.get('speed', ''),
                'pace': details.get('pace', ''),
                'gender': details.get('gender', '')
            }
            csv_data.append(row)
        
        df = pd.DataFrame(csv_data)
        csv_filename = f"{filename_prefix}.csv"
        df.to_csv(csv_filename, index=False)
        print(f"Saved summary data to {csv_filename}")
        
        # Print summary
        completed = sum(1 for p in self.participants_data if p.get('detailed_info', {}).get('distance'))
        print(f"\nSummary:")
        print(f"Total participants: {len(self.participants_data)}")
        print(f"Detailed info collected: {completed}")
        print(f"Success rate: {completed/len(self.participants_data)*100:.1f}%")


def main():
    parser = argparse.ArgumentParser(description="Scrape participants from resultsbase.net")
    parser.add_argument("event_id", help="The event ID")
    parser.add_argument("event_name", help="The event name")
    args = parser.parse_args()
    
    event_url = f"https://resultsbase.net/event/{args.event_id}/participants?"
    
    scraper = CompleteParticipantScraper()
    
    # Ask user what they want to do
    print("Options:")
    print("1. Get participant list only (fast)")
    print("2. Get sample with details (first 10 participants)")
    print("3. Get ALL participants with full details (will take ~2 hours)")
    
    choice = input("Enter choice (1/2/3): ").strip()
    
    if choice == "1":
        # Just get the participant list
        scraper.participants_data = scraper.get_all_participants(event_url)
        scraper.save_final_data(f"{args.event_name}_list_only")
    elif choice == "2":
        # Sample run
        scraper.scrape_complete_data(event_url, sample_only=True)
        scraper.save_final_data(f"{args.event_name}_sample")
    elif choice == "3":
        # Full run
        scraper.scrape_complete_data(event_url, sample_only=False)
        scraper.save_final_data(f"{args.event_name}_complete")
    else:
        print("Invalid choice!")


if __name__ == "__main__":
    main()