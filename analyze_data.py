#!/usr/bin/env python3
"""
Analysis script for participant data
"""

import json
import pandas as pd
from datetime import datetime, timedelta


def analyze_progress_data():
    """Analyze the progress data if available"""
    try:
        with open('progress_participants.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print("=" * 50)
        print("PARTICIPANT DATA ANALYSIS")
        print("=" * 50)
        
        print(f"Total participants: {len(data)}")
        
        # Count how many have detailed info
        detailed_count = sum(1 for p in data if p.get('detailed_info', {}).get('distance'))
        print(f"Participants with detailed info: {detailed_count}")
        print(f"Progress: {detailed_count/len(data)*100:.1f}%")
        
        if detailed_count > 0:
            print("\n" + "=" * 30)
            print("SAMPLE PARTICIPANT DATA")
            print("=" * 30)
            
            # Show sample data
            for p in data[:3]:
                if p.get('detailed_info', {}).get('distance'):
                    print(f"\nParticipant: {p['name']} (Bib #{p['bib_number']})")
                    details = p['detailed_info']
                    print(f"  Distance: {details.get('distance', 'N/A')}")
                    print(f"  Chip Time: {details.get('chip time', 'N/A')}")
                    print(f"  Speed: {details.get('speed', 'N/A')}")
                    print(f"  Gender: {details.get('gender', 'N/A')}")
                    break
            
            print("\n" + "=" * 30)
            print("PERFORMANCE ANALYSIS")
            print("=" * 30)
            
            # Extract performance data
            performance_data = []
            for p in data:
                details = p.get('detailed_info', {})
                if details.get('chip time') and details.get('distance'):
                    try:
                        # Parse chip time (format: "6:54:10")
                        time_str = details['chip time']
                        time_parts = time_str.split(':')
                        if len(time_parts) == 3:
                            hours = int(time_parts[0])
                            minutes = int(time_parts[1])
                            seconds = int(time_parts[2])
                            total_seconds = hours * 3600 + minutes * 60 + seconds
                            
                            # Parse distance (format: "162 km")
                            distance_str = details['distance'].replace(' km', '')
                            distance_km = float(distance_str)
                            
                            performance_data.append({
                                'name': p['name'],
                                'bib_number': p['bib_number'],
                                'chip_time_seconds': total_seconds,
                                'chip_time_formatted': time_str,
                                'distance_km': distance_km,
                                'speed_calculated': distance_km / (total_seconds / 3600),
                                'gender': details.get('gender', 'Unknown')
                            })
                    except:
                        continue
            
            if performance_data:
                df = pd.DataFrame(performance_data)
                
                print(f"Participants with valid performance data: {len(df)}")
                print(f"\nFastest participants:")
                fastest = df.nlargest(5, 'speed_calculated')
                for _, row in fastest.iterrows():
                    print(f"  {row['name']} - {row['speed_calculated']:.2f} km/h ({row['chip_time_formatted']})")
                
                print(f"\nGender distribution:")
                gender_counts = df['gender'].value_counts()
                for gender, count in gender_counts.items():
                    percentage = count / len(df) * 100
                    print(f"  {gender}: {count} ({percentage:.1f}%)")
                
                print(f"\nAverage speed: {df['speed_calculated'].mean():.2f} km/h")
                print(f"Median speed: {df['speed_calculated'].median():.2f} km/h")
                
                # Time analysis
                df['chip_time_hours'] = df['chip_time_seconds'] / 3600
                print(f"\nTime statistics:")
                print(f"  Fastest time: {df.loc[df['chip_time_seconds'].idxmin(), 'chip_time_formatted']}")
                print(f"  Slowest time: {df.loc[df['chip_time_seconds'].idxmax(), 'chip_time_formatted']}")
                print(f"  Average time: {timedelta(seconds=int(df['chip_time_seconds'].mean()))}")
        
        print("\n" + "=" * 30)
        print("CLUB ANALYSIS")
        print("=" * 30)
        
        # Club analysis
        clubs = [p.get('club') for p in data if p.get('club')]
        if clubs:
            club_counts = pd.Series(clubs).value_counts()
            print(f"Total clubs represented: {len(club_counts)}")
            print("Top 5 clubs by participation:")
            for club, count in club_counts.head().items():
                print(f"  {club}: {count} participants")
        else:
            print("No club information available yet")
            
    except FileNotFoundError:
        print("No progress data found. Run the scraper first.")
    except Exception as e:
        print(f"Error analyzing data: {e}")


if __name__ == "__main__":
    analyze_progress_data()