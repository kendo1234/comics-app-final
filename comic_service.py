import pandas as pd
import os
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import json
import unicodedata

@dataclass
class Comic:
    title: str
    volume: str
    writer: str
    artist: str
    id: Optional[int] = None
    volume_title: str = ""

def _clean_cell(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value).strip()

def _plain(text: str) -> str:
    """Lower case without accents, so "jimenez" finds Jiménez."""
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()

class ComicService:
    def __init__(self, csv_file: str = "Comics.csv", json_file: str = "comics_data.json"):
        self.csv_file = csv_file
        self.json_file = json_file
        self.comics = []
        self.next_id = 1
        self.load_data()
    
    def load_data(self):
        """Load comics from JSON storage, then pick up rows only in the CSV.

        The JSON file keeps each comic's stable id (image metadata is keyed by
        it), so its ids always win. CSV row positions are not used as ids,
        because they shift after a delete; CSV rows the JSON lacks (e.g. added
        by hand in a spreadsheet) get fresh ids instead.
        """
        self.comics = []
        if os.path.exists(self.json_file):
            try:
                with open(self.json_file, 'r') as f:
                    data = json.load(f)
                self.comics = [Comic(**comic_data) for comic_data in data]
            except Exception as e:
                print(f"Error loading JSON file: {e}")
                self.comics = []
        self.next_id = max((c.id or 0 for c in self.comics), default=0) + 1

        if os.path.exists(self.csv_file):
            try:
                df = pd.read_csv(self.csv_file)
                known = {(c.title.strip().lower(), c.volume.strip().lower()) for c in self.comics}
                for _, row in df.iterrows():
                    title, volume = str(row['Title']), str(row['Volume'])
                    if (title.strip().lower(), volume.strip().lower()) in known:
                        continue
                    self.comics.append(Comic(
                        id=self.next_id,
                        title=title,
                        volume=volume,
                        writer=str(row['Writer']),
                        artist=str(row['Artist']),
                        volume_title=_clean_cell(row.get('Volume Title', ''))
                    ))
                    known.add((title.strip().lower(), volume.strip().lower()))
                    self.next_id += 1
            except Exception as e:
                print(f"Error loading CSV file: {e}")

    def save_to_json(self):
        """Save all comics to JSON file"""
        try:
            with open(self.json_file, 'w') as f:
                json.dump([asdict(comic) for comic in self.comics], f, indent=2)
        except Exception as e:
            print(f"Error saving to JSON: {e}")
    
    def save_to_csv(self):
        """Save all comics to CSV file"""
        try:
            df = pd.DataFrame([{
                'Title': comic.title,
                'Volume': comic.volume,
                'Writer': comic.writer,
                'Artist': comic.artist,
                'Volume Title': comic.volume_title
            } for comic in self.comics])
            df.to_csv(self.csv_file, index=False)
        except Exception as e:
            print(f"Error saving to CSV: {e}")
    
    def check_duplicate(self, title: str, volume: str, exclude_id: int = None) -> bool:
        """Check if a comic with the same title and volume already exists"""
        for comic in self.comics:
            if (exclude_id is None or comic.id != exclude_id) and \
               comic.title.lower() == title.lower() and \
               comic.volume.lower() == volume.lower():
                return True
        return False
    
    def add_comic(self, title: str, volume: str, writer: str, artist: str, volume_title: str = "") -> Comic:
        """Add a new comic"""
        # Check for duplicates
        if self.check_duplicate(title, volume):
            raise ValueError(f"A comic with title '{title}' and volume '{volume}' already exists!")
        
        comic = Comic(
            id=self.next_id,
            title=title,
            volume=volume,
            writer=writer,
            artist=artist,
            volume_title=volume_title.strip()
        )
        self.comics.append(comic)
        self.next_id += 1
        self.save_to_json()
        self.save_to_csv()  # Auto-export to CSV
        return comic
    
    def add_multiple_comics(self, comics_data: List[Dict[str, str]]) -> List[Comic]:
        """Add multiple comics at once"""
        added_comics = []
        duplicates = []
        valid_comics = []
        seen = set()
        
        # First, validate all comics and check for duplicates
        for comic_data in comics_data:
            if all(key in comic_data and comic_data[key].strip() for key in ['title', 'volume', 'writer', 'artist']):
                title = comic_data['title'].strip()
                volume = comic_data['volume'].strip()
                
                # Check for duplicates
                key = (title.lower(), volume.lower())
                if key in seen or self.check_duplicate(title, volume):
                    duplicates.append(f"{title} (Volume {volume})")
                else:
                    seen.add(key)
                    valid_comics.append({
                        'title': title,
                        'volume': volume,
                        'writer': comic_data['writer'].strip(),
                        'artist': comic_data['artist'].strip(),
                        'volume_title': str(comic_data.get('volume_title', '')).strip()
                    })
        
        # If there are duplicates, raise error before adding any comics
        if duplicates:
            raise ValueError(f"Duplicate comics found: {', '.join(duplicates)}")
        
        # Add all valid comics
        for comic_data in valid_comics:
            comic = Comic(
                id=self.next_id,
                title=comic_data['title'],
                volume=comic_data['volume'],
                writer=comic_data['writer'],
                artist=comic_data['artist'],
                volume_title=comic_data['volume_title']
            )
            self.comics.append(comic)
            added_comics.append(comic)
            self.next_id += 1
        
        if added_comics:
            self.save_to_json()
            self.save_to_csv()  # Auto-export to CSV
        
        return added_comics

    def add_comics_from_json_payload(self, payload: str) -> List[Comic]:
        """Add comics from a JSON payload string."""
        try:
            parsed_payload = json.loads(payload)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON payload: {e.msg}") from e

        if isinstance(parsed_payload, dict):
            if 'comics' not in parsed_payload:
                raise ValueError("JSON object payloads must include a 'comics' array.")
            comics_data = parsed_payload['comics']
        elif isinstance(parsed_payload, list):
            comics_data = parsed_payload
        else:
            raise ValueError("JSON payload must be an array of comics or an object with a 'comics' array.")

        if not isinstance(comics_data, list) or not comics_data:
            raise ValueError("JSON payload must include at least one comic entry.")

        normalized_comics = []
        for index, comic_data in enumerate(comics_data, start=1):
            if not isinstance(comic_data, dict):
                raise ValueError(f"Comic #{index} must be a JSON object.")

            normalized_comics.append({
                'title': str(comic_data.get('title', '')).strip(),
                'volume': str(comic_data.get('volume', '')).strip(),
                'writer': str(comic_data.get('writer', '')).strip(),
                'artist': str(comic_data.get('artist', '')).strip(),
            })
            normalized_comics[-1]['volume_title'] = str(comic_data.get('volume_title', '')).strip()

        if not any(all(comic[k] for k in ('title', 'volume', 'writer', 'artist')) for comic in normalized_comics):
            raise ValueError("JSON payload must include at least one complete comic entry.")

        return self.add_multiple_comics(normalized_comics)
    
    def get_all_comics(self) -> List[Comic]:
        """Get all comics"""
        return self.comics.copy()
    
    def get_comic_by_id(self, comic_id: int) -> Optional[Comic]:
        """Get a comic by ID"""
        for comic in self.comics:
            if comic.id == comic_id:
                return comic
        return None
    
    def update_comic(self, comic_id: int, title: str = None, volume: str = None, 
                    writer: str = None, artist: str = None,
                    volume_title: str = None) -> Optional[Comic]:
        """Update a comic"""
        comic = self.get_comic_by_id(comic_id)
        if comic:
            # Check for duplicates if title or volume is being changed
            new_title = title if title is not None else comic.title
            new_volume = volume if volume is not None else comic.volume
            
            if (title is not None or volume is not None) and \
               self.check_duplicate(new_title, new_volume, exclude_id=comic_id):
                raise ValueError(f"A comic with title '{new_title}' and volume '{new_volume}' already exists!")
            
            if title is not None:
                comic.title = title
            if volume is not None:
                comic.volume = volume
            if writer is not None:
                comic.writer = writer
            if artist is not None:
                comic.artist = artist
            if volume_title is not None:
                comic.volume_title = volume_title.strip()
            self.save_to_json()
            self.save_to_csv()  # Auto-export to CSV
            return comic
        return None
    
    def delete_comic(self, comic_id: int) -> bool:
        """Delete a comic"""
        for i, comic in enumerate(self.comics):
            if comic.id == comic_id:
                del self.comics[i]
                self.save_to_json()
                self.save_to_csv()  # Auto-export to CSV
                return True
        return False
    
    def search_comics(self, query: str) -> List[Comic]:
        """Search comics by title, volume, volume title, writer, or artist.

        Every word must match, but words can match different fields, so
        "batman failsafe" finds the Failsafe volume of Batman.
        """
        terms = _plain(query).split()
        if not terms:
            return []
        return [
            comic for comic in self.comics
            if all(self._matches_term(comic, term) for term in terms)
        ]

    @staticmethod
    def _matches_term(comic: Comic, term: str) -> bool:
        volume = _plain(comic.volume.strip())
        # Plain volume numbers must match exactly, so "1" doesn't find volume 10
        if term == volume:
            return True
        fields = [comic.title, comic.writer, comic.artist, comic.volume_title or '']
        if not volume.isdigit():
            fields.append(volume)
        return any(term in _plain(field) for field in fields)
    
    def export_to_csv(self, filename: str = None):
        """Export all comics to CSV file"""
        if filename is None:
            filename = self.csv_file
        self.save_to_csv()
        return filename
