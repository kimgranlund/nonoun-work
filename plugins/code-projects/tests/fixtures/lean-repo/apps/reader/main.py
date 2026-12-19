"""Synthetic reader: prints a sketch file from disk."""
import sys

if __name__ == '__main__':
    print(open(sys.argv[1], encoding='utf-8').read())
