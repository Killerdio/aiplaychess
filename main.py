
import os
import sys
import argparse
from src.gui import ChessGUI

def find_engine():
    # Look for pikafish executable in current directory or subdirectories
    base_dir = os.path.dirname(os.path.abspath(__file__))
    engine_dir = os.path.join(base_dir, "皮卡鱼 20260131")
    
    if os.path.exists(engine_dir):
        # Prefer avx2, then others
        priorities = [
            "pikafish-avx2.exe",
            "pikafish-bmi2.exe",
            "pikafish-sse41-popcnt.exe",
            "pikafish-avx512.exe"
        ]
        
        for name in priorities:
            path = os.path.join(engine_dir, name)
            if os.path.exists(path):
                return path
                
        # If not found, look for any .exe starting with pikafish
        for file in os.listdir(engine_dir):
            if file.startswith("pikafish") and file.endswith(".exe"):
                return os.path.join(engine_dir, file)
                
    return None

def main():
    parser = argparse.ArgumentParser(description="Chinese Chess AI")
    parser.add_argument("--engine", type=str, help="Path to Pikafish engine executable")
    parser.add_argument("--mode", type=str, default="pve", choices=["pvp", "pve"], help="Game mode: pvp or pve")
    
    args = parser.parse_args()
    
    engine_path = args.engine
    if not engine_path and args.mode == "pve":
        engine_path = find_engine()
        if not engine_path:
            print("Warning: Pikafish engine not found. Game will run in PvP mode or AI will not work.")
        else:
            print(f"Using engine: {engine_path}")
            
    gui = ChessGUI(engine_path if args.mode == "pve" else None)
    gui.game_mode = args.mode
    gui.run()

if __name__ == "__main__":
    main()
