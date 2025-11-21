#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Profile Instrumenter for C++ files
Automatically adds/removes SCOPED_LOG_METHOD profiling macros to C++ methods.
"""

import re
import argparse
import sys
from pathlib import Path
from typing import List, Tuple, Optional
import shutil


class CppProfileInstrumenter:
    """Handles instrumentation of C++ files with profiling macros."""

    def __init__(self, verbose: bool = False, backup: bool = True, dry_run: bool = False, profile_path: str = None):
        self.verbose = verbose
        self.backup = backup
        self.dry_run = dry_run
        self.profile_path = Path(profile_path).resolve() if profile_path else None
        self.stats = {
            'files_processed': 0,
            'methods_instrumented': 0,
            'methods_skipped': 0,
            'methods_removed': 0,
            'includes_added': 0,
            'includes_removed': 0
        }

    def log(self, message: str):
        """Print message if verbose mode is enabled."""
        if self.verbose:
            print(f"  {message}")

    def calculate_relative_include(self, cpp_file_path: Path) -> str:
        """
        Calculate relative path from cpp file to profile.h.
        Returns the include path string to use in #include directive.
        """
        if self.profile_path is None:
            return "profile.h"

        # Get absolute paths
        cpp_abs = cpp_file_path.resolve()
        cpp_dir = cpp_abs.parent
        profile_abs = self.profile_path

        try:
            # Calculate relative path from cpp directory to profile.h
            relative_path = profile_abs.relative_to(cpp_dir)
            # Convert to forward slashes for C++ include
            include_path = str(relative_path).replace('\\', '/')
            self.log(f"Calculated include path: {include_path}")
            return include_path
        except ValueError:
            # Files are on different drives or relative path is complex
            # Use os.path.relpath for cross-platform relative path calculation
            import os
            relative_path = os.path.relpath(str(profile_abs), str(cpp_dir))
            # Convert to forward slashes for C++ include
            include_path = relative_path.replace('\\', '/')
            self.log(f"Calculated include path (relpath): {include_path}")
            return include_path

    def process_files(self, files: List[str], remove_mode: bool = False):
        """Process multiple C++ files."""
        for file_path in files:
            path = Path(file_path)

            if not path.exists():
                print(f"[X] File not found: {file_path}")
                continue

            if path.suffix not in ['.cpp', '.cxx', '.cc']:
                print(f"[-] Skipping non-cpp file: {file_path}")
                continue

            print(f"\nProcessing: {file_path}")

            try:
                if remove_mode:
                    self.remove_profiler(path)
                else:
                    self.add_profiler(path)
                self.stats['files_processed'] += 1
            except Exception as e:
                print(f"[X] Error processing {file_path}: {e}")

    def add_profiler(self, file_path: Path):
        """Add profiling instrumentation to a C++ file."""
        content = file_path.read_text(encoding='utf-8')
        original_content = content

        # Calculate relative path to profile.h
        relative_include = self.calculate_relative_include(file_path)

        # Step 1: Add #include "profile.h" if not present
        content, include_added = self.ensure_profile_include(content, relative_include)
        if include_added:
            print(f"  [+] Added #include \"{relative_include}\"")
            self.stats['includes_added'] += 1

        # Step 2: Find and instrument methods
        content, instrumented_count, skipped_count = self.instrument_methods(content)

        for _ in range(instrumented_count):
            print(f"  [+] Method instrumented")

        for _ in range(skipped_count):
            print(f"  [-] Method already instrumented")

        self.stats['methods_instrumented'] += instrumented_count
        self.stats['methods_skipped'] += skipped_count

        # Step 3: Write back if changes were made
        if content != original_content:
            if not self.dry_run:
                if self.backup:
                    self.create_backup(file_path)
                file_path.write_text(content, encoding='utf-8')
            print(f"  Summary: {instrumented_count} methods instrumented")
        else:
            print("  No changes needed")

    def remove_profiler(self, file_path: Path):
        """Remove profiling instrumentation from a C++ file."""
        content = file_path.read_text(encoding='utf-8')
        original_content = content

        # Step 1: Remove SCOPED_LOG_METHOD lines
        content, removed_count = self.remove_scoped_log_method(content)

        # Step 2: Remove #include "profile.h" if no profiler macros remain
        content, include_removed = self.remove_profile_include_if_unused(content)

        if removed_count > 0:
            print(f"  [+] Removed {removed_count} SCOPED_LOG_METHOD macro(s)")
            self.stats['methods_removed'] += removed_count

        if include_removed:
            print("  [+] Removed #include \"profile.h\"")
            self.stats['includes_removed'] += 1

        # Step 3: Write back if changes were made
        if content != original_content:
            if not self.dry_run:
                if self.backup:
                    self.create_backup(file_path)
                file_path.write_text(content, encoding='utf-8')
            print(f"  Summary: Profiler removed from file")
        else:
            print("  No profiler instrumentation found")

    def ensure_profile_include(self, content: str, include_path: str = "profile.h") -> Tuple[str, bool]:
        """
        Ensure #include for profile.h is present in the file.
        Returns: (modified_content, was_added)
        """
        # Escape special regex characters in the path
        escaped_path = re.escape(include_path)

        # Check if already included (check for the specific path or generic profile.h)
        if re.search(rf'#include\s*[<"]{escaped_path}[>"]', content) or \
           re.search(r'#include\s*[<"].*profile\.h[>"]', content):
            return content, False

        # Find the last #include statement
        include_pattern = r'^#include\s+[<"][^>"]+[>"]'
        lines = content.split('\n')
        last_include_idx = -1

        for idx, line in enumerate(lines):
            if re.match(include_pattern, line.strip()):
                last_include_idx = idx

        # Insert after last include, or at the beginning
        include_line = f'#include "{include_path}"'
        if last_include_idx >= 0:
            lines.insert(last_include_idx + 1, include_line)
        else:
            # No includes found, add after initial comments/pragma
            insert_idx = 0
            for idx, line in enumerate(lines):
                stripped = line.strip()
                if stripped.startswith('//') or stripped.startswith('/*') or \
                   stripped.startswith('*') or stripped.startswith('#pragma') or \
                   stripped == '':
                    insert_idx = idx + 1
                else:
                    break
            lines.insert(insert_idx, include_line)
            lines.insert(insert_idx + 1, '')  # Add empty line

        return '\n'.join(lines), True

    def instrument_methods(self, content: str) -> Tuple[str, int, int]:
        """
        Find all C++ method definitions and add SCOPED_LOG_METHOD.
        Returns: (modified_content, instrumented_count, skipped_count)
        """
        lines = content.split('\n')
        instrumented = 0
        skipped = 0
        i = 0

        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            # Skip lines that are clearly not method definitions
            if not stripped or stripped.startswith('//') or stripped.startswith('/*'):
                i += 1
                continue

            # Pattern to match method definitions with REQUIRED return type
            # Format: ReturnType ClassName::methodName(
            # Matches: void Class::method(, int Class::method(, QString* Class::method(
            # Also matches constructors/destructors: Class::Class(, Class::~Class(

            # First, try to match constructor/destructor (no return type)
            ctor_dtor_pattern = r'^(\w+(?:<[^>]+>)?)::(~?\1)\s*\('
            ctor_match = re.search(ctor_dtor_pattern, stripped)

            if ctor_match:
                # Constructor or destructor
                class_name = ctor_match.group(1)
                method_name = ctor_match.group(2)
                method_full_name = f"{class_name}::{method_name}"
                self.log(f"Found constructor/destructor: {method_full_name} at line {i+1}")
                match = ctor_match
            else:
                # Regular method - MUST have return type
                # Pattern: ReturnType[*&] ClassName::methodName(
                # The key: only ONE space between return type and ClassName, and ONLY after *, &, or word
                # Valid: "void ClassName::", "int* ClassName::", "QString& ClassName::"
                # Invalid: "value = QSqlQueryModel::" (has = before Class)
                method_pattern = r'^([\w:<>,]+)\s*([\*&]+)?\s+(\w+(?:<[^>]+>)?)::(~?\w+)\s*\('
                method_match = re.search(method_pattern, stripped)

                if method_match:
                    return_type = method_match.group(1)
                    pointer_ref = method_match.group(2) or ''  # *, &, or empty
                    class_name = method_match.group(3)
                    method_name = method_match.group(4)
                    method_full_name = f"{class_name}::{method_name}"
                    full_return_type = return_type + pointer_ref

                    # Additional validation: return type should not be a keyword that indicates non-definition
                    invalid_keywords = ['return', 'emit', 'if', 'while', 'for', 'switch',
                                       'case', 'delete', 'new', 'throw', 'catch', 'Q_ARG']
                    if return_type in invalid_keywords:
                        i += 1
                        continue

                    self.log(f"Found method: {method_full_name} (return type: {full_return_type}) at line {i+1}")
                    match = method_match
                else:
                    match = None

            if match:
                class_name = match.group(1) if ctor_match else match.group(3)
                method_name = match.group(2) if ctor_match else match.group(4)
                method_full_name = f"{class_name}::{method_name}"

                # Check if the line ends with semicolon (function declaration, not definition)
                if stripped.rstrip().endswith(';'):
                    i += 1
                    continue

                # Find the opening brace
                brace_line_idx = self.find_opening_brace(lines, i)

                if brace_line_idx is not None:
                    # Check if already instrumented
                    if self.is_already_instrumented(lines, brace_line_idx):
                        self.log(f"Already instrumented: {method_full_name}")
                        skipped += 1
                        i = brace_line_idx + 1
                        continue

                    # Get indentation
                    indent = self.get_method_body_indent(lines[brace_line_idx])

                    # Check if brace is on its own line or has code after it
                    brace_line = lines[brace_line_idx]
                    brace_pos = brace_line.find('{')
                    after_brace = brace_line[brace_pos + 1:].strip()

                    if after_brace and after_brace != '' and not after_brace.startswith('//'):
                        # Code on same line as brace, need to split
                        before_brace = brace_line[:brace_pos + 1]
                        lines[brace_line_idx] = before_brace
                        lines.insert(brace_line_idx + 1, f'{indent}SCOPED_LOG_METHOD("{method_full_name}")')
                        lines.insert(brace_line_idx + 2, f'{indent}{after_brace}')
                    else:
                        # Brace on its own line
                        lines.insert(brace_line_idx + 1, f'{indent}SCOPED_LOG_METHOD("{method_full_name}")')

                    instrumented += 1
                    self.log(f"Instrumented: {method_full_name}")
                    i = brace_line_idx + 2
                    continue

            i += 1

        return '\n'.join(lines), instrumented, skipped

    def find_opening_brace(self, lines: List[str], start_idx: int) -> Optional[int]:
        """
        Find the opening brace { for a method starting at start_idx.
        Handles constructor initializer lists.
        """
        # Look ahead up to 20 lines for the opening brace
        for i in range(start_idx, min(start_idx + 20, len(lines))):
            line = lines[i]
            # Skip lines with initializer lists (: member(value))
            if '{' in line:
                return i
        return None

    def is_already_instrumented(self, lines: List[str], brace_line_idx: int) -> bool:
        """Check if the method after brace_line_idx already has SCOPED_LOG_METHOD."""
        # Check next few lines for SCOPED_LOG_METHOD
        for i in range(brace_line_idx + 1, min(brace_line_idx + 5, len(lines))):
            if 'SCOPED_LOG_METHOD' in lines[i]:
                return True
        return False

    def get_method_body_indent(self, brace_line: str) -> str:
        """Get the indentation for the method body (one level deeper than brace)."""
        # Get indent of the brace line
        brace_indent = len(brace_line) - len(brace_line.lstrip())
        # Add 4 spaces (or detect if tabs are used)
        if '\t' in brace_line[:brace_indent + 1]:
            return '\t' * (brace_indent // 4 + 1)
        else:
            return ' ' * (brace_indent + 4)

    def remove_scoped_log_method(self, content: str) -> Tuple[str, int]:
        """
        Remove all SCOPED_LOG_METHOD lines from content.
        Returns: (modified_content, removed_count)
        """
        lines = content.split('\n')
        filtered_lines = []
        removed = 0

        for line in lines:
            if 'SCOPED_LOG_METHOD' in line and line.strip().startswith('SCOPED_LOG_METHOD'):
                removed += 1
                continue
            filtered_lines.append(line)

        return '\n'.join(filtered_lines), removed

    def remove_profile_include_if_unused(self, content: str) -> Tuple[str, bool]:
        """
        Remove #include "profile.h" if no profiler macros are used.
        Returns: (modified_content, was_removed)
        """
        # Check if any profiler macros are still used
        profiler_macros = ['LOG_DURATION', 'SCOPED_LOG_METHOD']
        for macro in profiler_macros:
            if macro in content:
                return content, False  # Still in use

        # Remove the include
        lines = content.split('\n')
        filtered_lines = []
        removed = False

        for line in lines:
            if re.search(r'#include\s*[<"]profile\.h[>"]', line):
                removed = True
                continue
            filtered_lines.append(line)

        return '\n'.join(filtered_lines), removed

    def create_backup(self, file_path: Path):
        """Create a backup of the file with .bak extension."""
        backup_path = file_path.with_suffix(file_path.suffix + '.bak')
        shutil.copy2(file_path, backup_path)
        self.log(f"Backup created: {backup_path}")

    def print_summary(self):
        """Print final statistics."""
        print("\n" + "="*50)
        print("SUMMARY")
        print("="*50)
        print(f"Files processed: {self.stats['files_processed']}")
        print(f"Methods instrumented: {self.stats['methods_instrumented']}")
        print(f"Methods skipped (already instrumented): {self.stats['methods_skipped']}")
        print(f"Methods removed: {self.stats['methods_removed']}")
        print(f"Includes added: {self.stats['includes_added']}")
        print(f"Includes removed: {self.stats['includes_removed']}")


def main():
    parser = argparse.ArgumentParser(
        description='Automatically add/remove SCOPED_LOG_METHOD profiling macros to C++ methods.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Add profiler to files
  python profile_instrumenter.py file1.cpp file2.cpp

  # Remove profiler from files
  python profile_instrumenter.py --remove file1.cpp file2.cpp

  # Dry run to see changes without modifying files
  python profile_instrumenter.py --dry-run file1.cpp

  # Verbose output with backup
  python profile_instrumenter.py -v -b file1.cpp
        """
    )

    parser.add_argument('files', nargs='+', help='C++ source files to process')
    parser.add_argument('-r', '--remove', action='store_true',
                        help='Remove profiler instrumentation instead of adding')
    parser.add_argument('-p', '--profile-path', type=str, default=None,
                        help='Path to profile.h file (absolute or relative). If specified, '
                             'relative include paths will be calculated for each .cpp file. '
                             'Example: -p sw_main/profile.h or -p C:/Users/rda/sw_main/profile.h')
    parser.add_argument('-d', '--dry-run', action='store_true',
                        help='Show changes without modifying files')
    parser.add_argument('-b', '--backup', action='store_true', default=True,
                        help='Create .bak files before modification (default: enabled)')
    parser.add_argument('--no-backup', action='store_true',
                        help='Do not create backup files')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Verbose output')

    args = parser.parse_args()

    # Handle backup flag
    backup = args.backup and not args.no_backup

    # Create instrumenter
    instrumenter = CppProfileInstrumenter(
        verbose=args.verbose,
        backup=backup,
        dry_run=args.dry_run,
        profile_path=args.profile_path
    )

    # Process files
    instrumenter.process_files(args.files, remove_mode=args.remove)

    # Print summary
    instrumenter.print_summary()


if __name__ == '__main__':
    main()
