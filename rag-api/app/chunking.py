from typing import List, Dict, Any, Optional
from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_text(content: str, title: Optional[str] = None) -> List[Dict[str, Any]]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.split_text(content)
    items: List[Dict[str, Any]] = []
    for idx, ch in enumerate(chunks):
        items.append({
            "content": ch,
            "title": title,
            "chunk_index": idx,
            "token_count": int(len(ch.split()) * 1.3),
            "metadata": {}
        })
    return items
