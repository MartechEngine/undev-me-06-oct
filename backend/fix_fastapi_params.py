#!/usr/bin/env python3
"""
Script to fix FastAPI parameter errors across all endpoints.
Replaces incorrect Query usage with Path for URL path parameters.
"""

import os
import re
from pathlib import Path

def fix_fastapi_params():
    """Fix FastAPI parameter errors in all endpoint files."""
    
    endpoints_dir = Path("app/api/v1/endpoints")
    
    # Pattern to match path parameters that incorrectly use Query
    patterns = [
        # Match: project_id: int = Query(...)
        (r'(\s+)(project_id:\s*int)\s*=\s*Query\([^)]*\)', r'\1\2 = Path(..., description="Project ID")'),
        # Match: project_id: int,  (without explicit Query/Path)
        (r'(\s+)(project_id:\s*int),(\s*$)', r'\1\2 = Path(..., description="Project ID"),\3'),
        # Match other common path params
        (r'(\s+)(user_id:\s*int)\s*=\s*Query\([^)]*\)', r'\1\2 = Path(..., description="User ID")'),
        (r'(\s+)(scan_id:\s*str)\s*=\s*Query\([^)]*\)', r'\1\2 = Path(..., description="Scan ID")'),
        (r'(\s+)(task_id:\s*str)\s*=\s*Query\([^)]*\)', r'\1\2 = Path(..., description="Task ID")'),
    ]
    
    # Files to process
    files_to_fix = []
    
    for file_path in endpoints_dir.glob("*.py"):
        if file_path.name == "__init__.py":
            continue
            
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Check if file needs fixing
        needs_fix = False
        for pattern, _ in patterns:
            if re.search(pattern, content):
                needs_fix = True
                break
                
        if needs_fix:
            files_to_fix.append(file_path)
    
    print(f"Found {len(files_to_fix)} files that need fixing:")
    for file_path in files_to_fix:
        print(f"  - {file_path}")
    
    # Fix each file
    for file_path in files_to_fix:
        print(f"\nFixing {file_path}...")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Apply patterns
        for pattern, replacement in patterns:
            content = re.sub(pattern, replacement, content, flags=re.MULTILINE)
        
        # Ensure Path is imported
        if "from fastapi import" in content and "Path" not in content:
            content = re.sub(
                r'(from fastapi import [^)]+)(\))',
                r'\1, Path\2',
                content
            )
            # Handle single line imports
            content = re.sub(
                r'(from fastapi import [^,\n]+)(\n)',
                lambda m: f"{m.group(1)}, Path{m.group(2)}" if "Path" not in m.group(1) else m.group(0),
                content
            )
        
        if content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"  ✓ Fixed {file_path}")
        else:
            print(f"  - No changes needed for {file_path}")

if __name__ == "__main__":
    os.chdir(Path(__file__).parent)
    fix_fastapi_params()
    print("\n✅ FastAPI parameter fixes completed!")
