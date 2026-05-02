# dfa.py
class TablatureDFA:
    def __init__(self):
        # Valid Character Sets
        self.digits = set("0123456789")
        self.operators = set("hp/\\brv")
        self.sustain = "-"
        self.bar_line = "|"

        # Visual Similarity Map for OCR Correction
        self.corrections = {
            'S': '5', 's': '5', '$': '5',
            'O': '0', 'o': '0', 'D': '0',
            'l': '1', 'I': '1', '!': '1',
            'Z': '2', 'B': '8', '&': '8',
            'g': '9', 'q': '9',
            't': '7', '+': '7'
        }

        # States
        self.START = "q0"
        self.NOTE_1 = "q1"
        self.NOTE_2 = "q2"
        self.OP_ACTIVE = "q3"

    def clean_and_validate(self, raw_line):
        """
        Takes a raw OCR line, applies heuristics to fix it, and returns a valid tab string.
        """
        current_state = self.START
        corrected_chars = []
        
        # Strip whitespace but keep internal structure
        clean_input = raw_line.strip()
        
        for char in clean_input:
            # 1. HEURISTIC CORRECTION
            # If char is invalid, check if it looks like a valid one
            proposed_char = char
            if char in self.corrections:
                proposed_char = self.corrections[char]

            # 2. STATE TRANSITIONS
            next_state = current_state # Default: stay put

            if current_state == self.START:
                if proposed_char in self.digits: next_state = self.NOTE_1
                elif proposed_char in [self.sustain, self.bar_line]: next_state = self.START
                else: proposed_char = '-' # Force invalid start to sustain

            elif current_state == self.NOTE_1:
                if proposed_char in self.digits: next_state = self.NOTE_2
                elif proposed_char in self.operators: next_state = self.OP_ACTIVE
                elif proposed_char in [self.sustain, self.bar_line]: next_state = self.START
                else: proposed_char = '-'

            elif current_state == self.NOTE_2:
                if proposed_char in self.digits: next_state = self.NOTE_1 # New note
                elif proposed_char in self.operators: next_state = self.OP_ACTIVE
                elif proposed_char in [self.sustain, self.bar_line]: next_state = self.START
                else: proposed_char = '-'

            elif current_state == self.OP_ACTIVE:
                if proposed_char in self.digits: next_state = self.NOTE_1
                else: 
                    # Operator must have a destination. If not, kill the operator.
                    proposed_char = '0' # Assume pull-off to 0
                    next_state = self.NOTE_1

            current_state = next_state
            corrected_chars.append(proposed_char)

        return "".join(corrected_chars)
