"""Synthetic editor: appends one stroke to a sketch file."""
import sys

if __name__ == '__main__':
    with open(sys.argv[1], 'a', encoding='utf-8') as f:
        f.write('stroke\n')
