
import os
import time
from src.engine import Engine

def find_engine():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    engine_dir = os.path.join(base_dir, "皮卡鱼 20260131")
    path = os.path.join(engine_dir, "pikafish-avx2.exe")
    if os.path.exists(path):
        return path
    return None

def test():
    engine_path = find_engine()
    if not engine_path:
        print("Engine not found")
        return

    print(f"Testing engine at: {engine_path}")
    engine = Engine(engine_path)
    engine.start()
    
    # Give it some time to init
    time.sleep(1)
    
    print("Sending position...")
    fen = "rnbakabnr/9/1c5c1/p1p1p1p1p/9/9/P1P1P1P1P/1C5C1/9/RNBAKABNR w - - 0 1"
    
    print("Thinking for 1000ms...")
    best_move = engine.get_best_move(fen, 1000)
    print(f"Best move: {best_move}")
    
    engine.stop()

if __name__ == "__main__":
    test()
