import sys
sys.path.insert(0, '.')
from data_manager import PoetryDataManager

print("Testing PoetryDataManager...")
dm = PoetryDataManager('./volumes')
print(f'Loaded {len(dm.poems)} poems')
print(f'Dynasties: {dm.get_all_dynasties()}')
print(f'Authors count: {len(dm.get_all_authors())}')
if dm.poems:
    print(f'First poem: {dm.poems[0].get("title")}')
    print(f'First poem author: {dm.poems[0].get("author")}')
    print(f'First poem dynasty: {dm.poems[0].get("dynasty")}')

print("\nTesting search...")
results = dm.search_poems(keyword="关雎", limit=10)
print(f"Found {len(results)} poems with keyword '关雎'")

print("\nTesting dynasty stats...")
stats = dm.get_dynasty_stats()
print(f"Dynasty stats: {stats}")

print("\nTesting author stats...")
author_stats = dm.get_author_stats(limit=10)
print(f"Top 10 authors: {author_stats}")
