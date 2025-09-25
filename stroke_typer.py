import pandas as pd
import os
import sys
import json

# Constants
VALID_KEYS = ['1', '2', '3', '4', '5', '6', '7', '8']
CONFIRM_KEY = '7'
CANCEL_KEY = '8'
EXIT_KEY = 'z'

prediction_list = []

CSV_FILENAME = "character_set_8.csv"
JSON_FILENAME = "prediction_dict.json"
# Get the directory where the current Python file is located
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def load_dataset():
    path = os.path.join(SCRIPT_DIR, CSV_FILENAME)
    return pd.read_csv(path)

def load_prediction_dict():
    path = os.path.join(SCRIPT_DIR, JSON_FILENAME)
    with open(path, 'r', encoding='utf-8') as f:
        prediction_dict = json.load(f)
    return prediction_dict

def get_prediction_list(character):
    prediction_list = PREDICTION_DICT.get(character, [])
    return prediction_list

def merge_texts(block_texts, prediction_list):
    # merges the elements of each list into b_0/p_0, b_1/p_1, etc.
    merged_texts = []
    for i in range(7):
        if i < len(block_texts) and i < len(prediction_list):
            if block_texts[i] == prediction_list[i]:
                merged_texts.append(block_texts[i])
            else:
                merged_texts.append(f"{block_texts[i]}/{prediction_list[i]}")
        elif i < len(block_texts):
            merged_texts.append(block_texts[i])
        elif i < len(prediction_list):
            merged_texts.append(prediction_list[i])
        else:
            merged_texts.append('')
    # Add the CANCEL_KEY at the end
    merged_texts.append(CANCEL_KEY)
    return merged_texts

def print_instructions():
    print('1:橫 2:豎(鉤) 3:撇 4:捺/點 5:折 7:Confirm 8:Backspace')

def ask_key():
    return input('Please enter a key (1-8) or "z" to exit: ').strip()

def print_current_status(current_input):
    print(f'\tYour String: {current_input}')
    next_index = len(current_input)
    matched_candidates = df[df['Stroke_Order'].str.startswith(current_input)]
    # Collect next possible stroke digits
    next_strokes = {
        stroke[next_index]
        for stroke in matched_candidates['Stroke_Order']
        if len(stroke) > next_index
    }
    # Include confirm key '7' if there's an exact match
    if current_input in matched_candidates['Stroke_Order'].values:
        next_strokes.add('7')
    # Always include cancel key '8'
    next_strokes.add('8')
    # Create a list of 8 values corresponding to '1' to '8'
    next_strokes_list = [str(i) if str(i) in next_strokes else '' for i in range(1, 9)]
    print('\t\tNext Possible Strokes:', next_strokes_list)
    return next_strokes_list

def print_candidates(matched_candidates):
    if isinstance(matched_candidates, pd.DataFrame):
        matched_candidates_list = matched_candidates['Character'].values
    else:
        matched_candidates_list = matched_candidates
    # Ensure the list has 7 elements exluding CANCEL_KEY
    if len(matched_candidates_list) < 7:
        matched_candidates_list = list(matched_candidates_list) + [''] * (7 - len(matched_candidates_list))
    # Add the CANCEL_KEY at the end
    matched_candidates_list = list(matched_candidates_list) + [CANCEL_KEY]
    print(matched_candidates_list)
    print('')
    return matched_candidates_list

def print_final_character(character):
    global prediction_list
    print('Final Character:', character, "\n")
    prediction_list = get_prediction_list(character)
    print('Prediction List:', prediction_list, "\n")
    print_instructions()
    return character

def Typer(key, current_input, matched_candidates, selecting_match ):
    global prediction_list
    block_texts = ['1', '2', '3', '4', '5', '', '7', '8']
    if not key in VALID_KEYS:
        return "error1", block_texts, current_input, matched_candidates, selecting_match 

    elif key == CANCEL_KEY:
        if not current_input and not selecting_match:
            prediction_list = []
            return "delete_command", block_texts, current_input, matched_candidates, selecting_match
        if current_input:
            current_input = current_input[:-1]
        block_texts = print_current_status(current_input)
        selecting_match = False
        return "", block_texts, current_input, matched_candidates, selecting_match

    elif selecting_match:
        if not (1 <= int(key) <= min(len(matched_candidates), 7)):
            print(f'\tType "8" to cancel or choose from ', end='')
            block_texts = print_candidates(matched_candidates)
            return "", block_texts, current_input, matched_candidates, selecting_match
        else:
            if isinstance(matched_candidates, pd.DataFrame):
                selected_char = matched_candidates.iloc[int(key) - 1]['Character']
            else:
                selected_char = matched_candidates[int(key) - 1]  # It's a list
            character = print_final_character(selected_char)
            current_input = ""
            matched_candidates = []
            selecting_match = False
            block_texts = merge_texts(block_texts, prediction_list)
            print('\t\tPrediction list2', prediction_list)
            return character, block_texts, current_input, matched_candidates, selecting_match

    elif key == CONFIRM_KEY:
        if not current_input:
            if not prediction_list:
                print('    No input to confirm; Continue typing')
                return "", block_texts, current_input, matched_candidates, selecting_match
            else:
                print('\tPicking from prediction list')
                selecting_match = True
                if len(prediction_list) <= 7:
                    block_texts = list(prediction_list) + [''] * (7 - len(prediction_list))
                    # Add the CANCEL_KEY at the end
                    block_texts = list(block_texts) + [CANCEL_KEY]
                print(block_texts)
                return "", block_texts, current_input, prediction_list, selecting_match
        matched_candidates = df[df['Stroke_Order'] == current_input]
        if matched_candidates.empty:
            print('    No exact match found.')
            current_input = current_input[:-1]
            print_current_status(current_input)
            return "", block_texts, current_input, matched_candidates, selecting_match
        elif len(matched_candidates) == 1:
            character = print_final_character(matched_candidates['Character'].values[0])
            current_input = ""
            matched_candidates = []
            selecting_match = False
            block_texts = merge_texts(block_texts, prediction_list)
            return character, block_texts, current_input, matched_candidates, selecting_match
        elif len(matched_candidates) <= 7:
            print('\tMultiple matches found, please select one.')
            print('\t\t', end='')
            block_texts = print_candidates(matched_candidates)
            selecting_match = True
            return "", block_texts, current_input, matched_candidates, selecting_match
        else:
            print('Too many matches, Error. This should be an impossible state.')
            return "error2", block_texts, current_input, matched_candidates, selecting_match
    else:
        current_input += key
        matched_candidates = df[df['Stroke_Order'].str.startswith(current_input)]
        if matched_candidates.empty:
            print('    No matches found, auto-deleting last input.')
            current_input = current_input[:-1]
            block_texts = print_current_status(current_input )
            return "", block_texts, current_input, matched_candidates, selecting_match
        elif len(matched_candidates) == 1:
            character = print_final_character(matched_candidates['Character'].values[0])
            current_input = ""
            matched_candidates = []
            selecting_match = False
            block_texts = merge_texts(block_texts, prediction_list)
            return character, block_texts, current_input, matched_candidates, selecting_match
        elif len(matched_candidates) <= 7:
            print(f'\tYour String: {current_input}')
            print('\t\tMatches found:', end=' ')
            block_texts = print_candidates(matched_candidates)
            selecting_match = True
            return "", block_texts, current_input, matched_candidates, selecting_match
        else:
            block_texts = print_current_status(current_input )
            return "", block_texts, current_input, matched_candidates, selecting_match

PREDICTION_DICT = load_prediction_dict()   
df = load_dataset()


if __name__ == "__main__":
    PREDICTION_DICT = load_prediction_dict()

    while True:
        print_instructions()
        current_input = ''
        matched_candidates = pd.DataFrame()
        selecting_match = False

        while True:
            sys.stdout.flush()
            key = ask_key()
            if key == EXIT_KEY:
                sys.exit(0)
            elif key == '':
                continue
            result, block_texts, current_input, matched_candidates, selecting_match = Typer(key, current_input, matched_candidates, selecting_match )
            print('\t\t', block_texts)
            if result in ["error1", "error2", "error3"]:
                print('Error occurred:', result)
                break