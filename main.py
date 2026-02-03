#!/usr/bin/env python3
"""
Project Structure Extractor & File Renamer

Extracts folder structure from a project and copies/renames files
based on their folder path. Designed for Terraform + Azure DevOps projects.

Usage:
    python project_extractor.py <source_dir> [options]

Examples:
    # Dry run (preview only)
    python project_extractor.py ./my-terraform-project --dry-run

    # Actually copy and rename files
    python project_extractor.py ./my-terraform-project --output ./extracted

    # Export structure to file
    python project_extractor.py ./my-terraform-project --export-structure structure.txt
"""

import os
import sys
import shutil
import argparse
from pathlib import Path
from datetime import datetime


# File patterns relevant to Terraform + Azure DevOps
INCLUDE_PATTERNS = {
    # Terraform
    '.tf', '.tfvars', '.tfstate', '.hcl',
    # Azure DevOps / YAML pipelines
    '.yml', '.yaml',
    # Common config files
    '.json', '.md', '.txt', '.sh', '.ps1', '.bat',
    # Git
    '.gitignore', '.gitattributes',
}

# Directories to skip
EXCLUDE_DIRS = {
    '.git', '.terraform', 'node_modules', '__pycache__',
    '.vscode', '.idea', 'venv', '.env', 'dist', 'build',
}


def should_include_file(filepath: Path) -> bool:
    """Check if file should be included based on extension."""
    name = filepath.name.lower()
    suffix = filepath.suffix.lower()
    
    # Include if extension matches
    if suffix in INCLUDE_PATTERNS:
        return True
    
    # Include specific filenames without extensions
    if name in {'.gitignore', '.gitattributes', 'dockerfile', 'makefile'}:
        return True
    
    # Include files that start with common patterns
    if name.startswith(('readme', 'license', 'changelog')):
        return True
        
    return False


def get_folder_structure(source_dir: Path) -> list[dict]:
    """
    Walk through directory and collect all files with metadata.
    Returns list of dicts with file info.
    """
    files = []
    source_dir = source_dir.resolve()
    
    for root, dirs, filenames in os.walk(source_dir):
        # Skip excluded directories
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        
        root_path = Path(root)
        relative_root = root_path.relative_to(source_dir)
        
        for filename in filenames:
            filepath = root_path / filename
            
            if not should_include_file(filepath):
                continue
            
            relative_path = filepath.relative_to(source_dir)
            
            files.append({
                'original_path': filepath,
                'relative_path': relative_path,
                'folder_parts': list(relative_root.parts),
                'filename': filename,
                'extension': filepath.suffix,
            })
    
    return files


def generate_new_filename(file_info: dict, separator: str = '__') -> str:
    """
    Generate new filename based on folder path.
    
    Example:
        modules/network/main.tf -> modules__network__main.tf
        pipelines/dev/deploy.yml -> pipelines__dev__deploy.yml
    """
    folder_parts = file_info['folder_parts']
    filename = file_info['filename']
    
    if folder_parts:
        prefix = separator.join(folder_parts)
        return f"{prefix}{separator}{filename}"
    else:
        return filename


def print_structure_tree(source_dir: Path, files: list[dict]) -> str:
    """Generate a tree-like structure representation."""
    lines = [f"📁 {source_dir.name}/"]
    
    # Group files by directory
    dir_files = {}
    for f in files:
        dir_key = str(f['relative_path'].parent)
        if dir_key not in dir_files:
            dir_files[dir_key] = []
        dir_files[dir_key].append(f['filename'])
    
    # Sort and print
    for dir_path in sorted(dir_files.keys()):
        if dir_path == '.':
            indent = "├── "
            for fname in sorted(dir_files[dir_path]):
                lines.append(f"{indent}📄 {fname}")
        else:
            depth = len(Path(dir_path).parts)
            dir_indent = "│   " * (depth - 1) + "├── "
            lines.append(f"{dir_indent}📁 {Path(dir_path).name}/")
            
            file_indent = "│   " * depth + "├── "
            for fname in sorted(dir_files[dir_path]):
                lines.append(f"{file_indent}📄 {fname}")
    
    return "\n".join(lines)


def export_file_list(files: list[dict], output_file: Path = None) -> str:
    """Export list of all file paths."""
    lines = [str(f['relative_path']) for f in files]
    content = "\n".join(sorted(lines))
    
    if output_file:
        output_file.write_text(content)
        print(f"✅ Exported file list to: {output_file}")
    
    return content


def copy_and_rename(files: list[dict], output_dir: Path, dry_run: bool = True, separator: str = '__') -> list[dict]:
    """
    Copy files to output directory with new names based on folder structure.
    
    Returns list of operations performed/planned.
    """
    operations = []
    
    for file_info in files:
        new_filename = generate_new_filename(file_info, separator)
        dest_path = output_dir / new_filename
        
        operation = {
            'source': file_info['original_path'],
            'destination': dest_path,
            'original_name': file_info['filename'],
            'new_name': new_filename,
        }
        operations.append(operation)
        
        if not dry_run:
            output_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file_info['original_path'], dest_path)
    
    return operations


def print_operations(operations: list[dict], dry_run: bool = True):
    """Pretty print the copy/rename operations."""
    mode = "DRY RUN - Preview" if dry_run else "EXECUTED"
    
    print(f"\n{'='*60}")
    print(f"📋 {mode}: Copy & Rename Operations")
    print(f"{'='*60}\n")
    
    # Find max lengths for alignment
    max_orig = max(len(op['original_name']) for op in operations) if operations else 0
    
    for op in operations:
        orig = op['original_name'].ljust(max_orig)
        new = op['new_name']
        print(f"  {orig}  →  {new}")
    
    print(f"\n{'='*60}")
    print(f"Total files: {len(operations)}")
    
    if dry_run:
        print("\n💡 To execute, run without --dry-run flag")


def main():
    parser = argparse.ArgumentParser(
        description='Extract project structure and copy/rename files based on folder names.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s ./terraform-project --dry-run
  %(prog)s ./terraform-project --output ./flat-output
  %(prog)s ./terraform-project --export-structure tree.txt
  %(prog)s ./terraform-project --separator "-"
        """
    )
    
    parser.add_argument('source', type=Path, help='Source directory to process')
    parser.add_argument('--output', '-o', type=Path, default=Path('./extracted'),
                        help='Output directory for renamed files (default: ./extracted)')
    parser.add_argument('--dry-run', '-n', action='store_true',
                        help='Preview changes without copying files')
    parser.add_argument('--export-structure', '-e', type=Path,
                        help='Export folder structure to file')
    parser.add_argument('--export-list', '-l', type=Path,
                        help='Export file list to file')
    parser.add_argument('--separator', '-s', default='__',
                        help='Separator for folder parts in new filename (default: __)')
    parser.add_argument('--show-tree', '-t', action='store_true',
                        help='Show folder structure tree')
    parser.add_argument('--include-all', '-a', action='store_true',
                        help='Include all files, not just Terraform/DevOps related')
    
    args = parser.parse_args()
    
    # Validate source directory
    if not args.source.exists():
        print(f"❌ Error: Source directory does not exist: {args.source}")
        sys.exit(1)
    
    if not args.source.is_dir():
        print(f"❌ Error: Source is not a directory: {args.source}")
        sys.exit(1)
    
    source_dir = args.source.resolve()
    
    print(f"\n🔍 Scanning: {source_dir}\n")
    
    # Get all files
    files = get_folder_structure(source_dir)
    
    if not files:
        print("⚠️  No matching files found.")
        sys.exit(0)
    
    print(f"📁 Found {len(files)} files\n")
    
    # Show tree if requested
    if args.show_tree:
        print(print_structure_tree(source_dir, files))
        print()
    
    # Export structure if requested
    if args.export_structure:
        tree = print_structure_tree(source_dir, files)
        args.export_structure.write_text(tree)
        print(f"✅ Exported structure tree to: {args.export_structure}")
    
    # Export file list if requested
    if args.export_list:
        export_file_list(files, args.export_list)
    
    # Perform copy and rename
    operations = copy_and_rename(
        files,
        args.output.resolve(),
        dry_run=args.dry_run,
        separator=args.separator
    )
    
    print_operations(operations, args.dry_run)
    
    if not args.dry_run:
        print(f"\n✅ Files copied to: {args.output.resolve()}")


if __name__ == '__main__':
    main()