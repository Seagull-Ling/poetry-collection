import os
import json
from typing import List, Dict, Optional, Tuple
from collections import defaultdict
import re


LINE_SYNONYMS = {
    "床前明月光": ["床前看月光"],
    "举头望明月": ["举头望山月"],
    "疑是地上霜": [],
    "低头思故乡": [],
}


class PoetryDataManager:
    def __init__(self, data_dir: str = "./volumes", load_all: bool = True):
        self.data_dir = data_dir
        self.poems: List[Dict] = []
        self.poems_by_uuid: Dict[str, Dict] = {}
        self.poems_by_author: Dict[str, List[Dict]] = defaultdict(list)
        self.poems_by_dynasty: Dict[str, List[Dict]] = defaultdict(list)
        self.poems_by_collection: Dict[str, List[Dict]] = defaultdict(list)
        self.line_index: Dict[str, List[Tuple[str, int, Dict]]] = defaultdict(list)
        self.first_char_index: Dict[str, List[Dict]] = defaultdict(list)
        self.poem_lines: Dict[str, List[str]] = {}
        self.clean_to_original: Dict[str, List[str]] = defaultdict(list)
        
        self._load_all_poems(load_all)
        self._build_indexes()
    
    def _load_all_poems(self, load_all: bool = True) -> None:
        if not os.path.exists(self.data_dir):
            return
        
        volume_files = sorted([f for f in os.listdir(self.data_dir) if f.endswith('.json')])
        
        if not load_all:
            volume_files = volume_files[:100]
        
        for volume_file in volume_files:
            file_path = os.path.join(self.data_dir, volume_file)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    poems = json.load(f)
                    for poem in poems:
                        if isinstance(poem, dict) and 'uuid' in poem:
                            self.poems.append(poem)
            except Exception as e:
                print(f"Error loading {file_path}: {e}")
        
        print(f"Loaded {len(self.poems)} poems")
    
    def _safe_str(self, value, default: str = '未知') -> str:
        if value is None:
            return default
        return str(value)
    
    def _build_indexes(self) -> None:
        for poem in self.poems:
            uuid = poem.get('uuid', '')
            author = self._safe_str(poem.get('author'), '未知')
            dynasty = self._safe_str(poem.get('dynasty'), '未知')
            collection_info = poem.get('collection_info', {})
            if collection_info is None:
                collection_info = {}
            collection = collection_info.get('collection', '未知') if isinstance(collection_info, dict) else '未知'
            collection = self._safe_str(collection, '未知')
            content = poem.get('content', '')
            
            self.poems_by_uuid[uuid] = poem
            self.poems_by_author[author].append(poem)
            self.poems_by_dynasty[dynasty].append(poem)
            self.poems_by_collection[collection].append(poem)
            
            lines = self._split_content_into_lines(content)
            self.poem_lines[uuid] = lines
            
            for line_idx, line in enumerate(lines):
                clean_line = self._clean_line(line)
                if len(clean_line) >= 2:
                    self.line_index[clean_line].append((uuid, line_idx, poem))
                    self.clean_to_original[clean_line].append(line)
                    first_char = clean_line[0]
                    self.first_char_index[first_char].append({
                        'poem': poem,
                        'line': clean_line,
                        'full_line': line,
                        'line_idx': line_idx
                    })
    
    def _split_content_into_lines(self, content: str) -> List[str]:
        lines = re.split(r'[，。！？；\n]', content)
        return [line.strip() for line in lines if line.strip()]
    
    def _clean_line(self, line: str) -> str:
        return re.sub(r'[，。！？、；：""''（）\s]', '', line)
    
    def _get_all_variations(self, clean_line: str) -> List[str]:
        variations = [clean_line]
        
        for std_line, variants in LINE_SYNONYMS.items():
            std_clean = self._clean_line(std_line)
            if clean_line == std_clean:
                for var in variants:
                    var_clean = self._clean_line(var)
                    if var_clean not in variations:
                        variations.append(var_clean)
            else:
                for var in variants:
                    var_clean = self._clean_line(var)
                    if clean_line == var_clean and std_clean not in variations:
                        variations.append(std_clean)
        
        return variations
    
    def search_poems(
        self,
        keyword: str = '',
        author: str = '',
        dynasty: str = '',
        collection: str = '',
        limit: int = 100
    ) -> List[Dict]:
        results = []
        
        for poem in self.poems:
            match = True
            
            if keyword:
                keyword_lower = keyword.lower()
                title = poem.get('title', '').lower()
                content = poem.get('content', '').lower()
                if keyword_lower not in title and keyword_lower not in content:
                    match = False
            
            if author and match:
                if author not in poem.get('author', ''):
                    match = False
            
            if dynasty and match:
                if dynasty != poem.get('dynasty', ''):
                    match = False
            
            if collection and match:
                collection_info = poem.get('collection_info', {})
                poem_collection = collection_info.get('collection', '') if isinstance(collection_info, dict) else ''
                if collection not in poem_collection:
                    match = False
            
            if match:
                results.append(poem)
                if len(results) >= limit:
                    break
        
        return results
    
    def get_poem_by_uuid(self, uuid: str) -> Optional[Dict]:
        return self.poems_by_uuid.get(uuid)
    
    def get_poems_by_author(self, author: str, exclude_uuid: str = None, limit: int = 10) -> List[Dict]:
        poems = self.poems_by_author.get(author, [])
        if exclude_uuid:
            poems = [p for p in poems if p.get('uuid') != exclude_uuid]
        return poems[:limit]
    
    def get_similar_poems(self, poem: Dict, limit: int = 5) -> List[Dict]:
        dynasty = poem.get('dynasty', '')
        collection_info = poem.get('collection_info', {})
        collection = collection_info.get('collection', '') if isinstance(collection_info, dict) else ''
        author = poem.get('author', '')
        
        similar = []
        
        for p in self.poems:
            if p.get('uuid') == poem.get('uuid'):
                continue
            
            score = 0
            
            if p.get('dynasty') == dynasty:
                score += 2
            
            p_collection_info = p.get('collection_info', {})
            p_collection = p_collection_info.get('collection', '') if isinstance(p_collection_info, dict) else ''
            if p_collection == collection:
                score += 3
            
            if p.get('author') == author:
                score += 1
            
            if score > 0:
                similar.append((p, score))
        
        similar.sort(key=lambda x: x[1], reverse=True)
        return [p[0] for p in similar[:limit]]
    
    def get_next_line(self, current_line: str) -> Optional[Tuple[str, Dict, int]]:
        clean_input = self._clean_line(current_line)
        
        variations = self._get_all_variations(clean_input)
        
        for var_clean in variations:
            if var_clean in self.line_index:
                for uuid, line_idx, poem in self.line_index[var_clean]:
                    lines = self.poem_lines.get(uuid, [])
                    if line_idx < len(lines) - 1:
                        return (lines[line_idx + 1], poem, line_idx + 1)
        
        for poem in self.poems:
            content = poem.get('content', '')
            lines = self._split_content_into_lines(content)
            
            for i, line in enumerate(lines):
                clean_line = self._clean_line(line)
                line_variations = self._get_all_variations(clean_line)
                
                for var in line_variations:
                    if var == clean_input and i < len(lines) - 1:
                        return (lines[i + 1], poem, i + 1)
        
        return None
    
    def find_poem_with_line(self, line: str) -> List[Dict]:
        clean_input = self._clean_line(line)
        variations = self._get_all_variations(clean_input)
        results = []
        
        for var_clean in variations:
            if var_clean in self.line_index:
                for uuid, line_idx, poem in self.line_index[var_clean]:
                    results.append({
                        'poem': poem,
                        'line_idx': line_idx,
                        'total_lines': len(self.poem_lines.get(uuid, [])),
                        'matched_line': var_clean
                    })
        
        return results
    
    def continue_poem_by_character(self, last_char: str, limit: int = 20) -> List[Dict]:
        results = self.first_char_index.get(last_char, [])
        return results[:limit]
    
    def get_all_dynasties(self) -> List[str]:
        return sorted(list(self.poems_by_dynasty.keys()))
    
    def get_all_authors(self) -> List[str]:
        return sorted(list(self.poems_by_author.keys()))
    
    def get_all_collections(self) -> List[str]:
        return sorted(list(self.poems_by_collection.keys()))
    
    def get_dynasty_stats(self) -> Dict[str, int]:
        return {d: len(poems) for d, poems in self.poems_by_dynasty.items()}
    
    def get_author_stats(self, limit: int = 50) -> Dict[str, int]:
        stats = {a: len(poems) for a, poems in self.poems_by_author.items()}
        sorted_stats = dict(sorted(stats.items(), key=lambda x: x[1], reverse=True)[:limit])
        return sorted_stats


poetry_manager = PoetryDataManager()
