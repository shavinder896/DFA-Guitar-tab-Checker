# music_theory.py
import re

class MusicEngine:
    def __init__(self):
        self.notes_map = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        self.string_offsets = {'e': 4, 'B': 11, 'G': 7, 'D': 2, 'A': 9, 'E': 4}
        
        self.scales = {
            "Major": {0, 2, 4, 5, 7, 9, 11},
            "Minor": {0, 2, 3, 5, 7, 8, 10},
            "Minor Pentatonic": {0, 3, 5, 7, 10},
            "Blues": {0, 3, 5, 6, 7, 10}
        }

    def analyze_block(self, tab_block):
        lines = tab_block.strip().split('\n')
        detected_notes = set()
        
        for line in lines:
            line = line.strip()
            if not line: continue
            
            # Guess string tuning from first char (default to 'e' if missing)
            string_name = line[0] if line[0] in self.string_offsets else 'e'
            root = self.string_offsets.get(string_name, 4)
            
            # Extract numbers (The DFA has already cleaned this line!)
            frets = [int(f) for f in re.findall(r'\d+', line)]
            
            for fret in frets:
                pitch = (root + fret) % 12
                detected_notes.add(pitch)
        
        return detected_notes

    def identify_scale(self, notes_set):
        matches = []
        if not notes_set: return ["No notes found"]

        for root_val in range(12):
            root_name = self.notes_map[root_val]
            for scale_name, intervals in self.scales.items():
                target_notes = {(root_val + i) % 12 for i in intervals}
                if notes_set.issubset(target_notes):
                    matches.append(f"{root_name} {scale_name}")
        
        return matches if matches else ["Unknown / Chromatic"]
