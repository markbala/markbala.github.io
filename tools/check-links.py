#!/usr/bin/env python3
"""Check local HTML references without making network requests."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit

SITE = 'https://mark.balakrishnan.sg'


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.anchors = set()
        self.references = []
        self.feed(path.read_text(encoding='utf-8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == 'id' or (tag == 'a' and key == 'name'):
                self.anchors.add(value)
            if key in ('href', 'src', 'poster') and value is not None:
                self.references.append((self.getpos()[0], key, value))


def exact_file(root, url_path):
    # Match URL case even on a case-insensitive development filesystem.
    path = root
    decoded_path = unquote(url_path)
    for part in decoded_path.split('/'):
        if not part or part == '.':
            continue
        if part == '..' or not path.is_dir():
            return None
        if part not in {child.name for child in path.iterdir()}:
            return None
        path = path / part
    if path.is_dir():
        if 'index.html' not in {child.name for child in path.iterdir()}:
            return None
        path = path / 'index.html'
    elif decoded_path.endswith('/'):
        return None
    return path if path.is_file() else None


def check(root):
    pages = {p: Page(p) for p in sorted(root.rglob('*.html'))
             if not any(part.startswith(('.', '_')) for part in p.relative_to(root).parts)}
    errors = []
    count = 0
    for path, page in pages.items():
        relative = path.relative_to(root).as_posix()
        source = SITE + '/' + quote(relative)
        for line, key, value in page.references:
            url = urlsplit(urljoin(source, value))
            if url.scheme not in ('http', 'https') or url.netloc != urlsplit(SITE).netloc:
                continue
            count += 1
            target = exact_file(root, url.path)
            reason = None
            if target is None:
                reason = 'missing file'
            elif url.fragment and target.suffix.lower() in ('.html', '.htm', '.svg'):
                target_page = pages.get(target) or Page(target)
                if unquote(url.fragment) not in target_page.anchors:
                    reason = 'missing anchor'
            if reason:
                errors.append(f'{relative}:{line}: {key}={value!r}: {reason}')
    return len(pages), count, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=Path(__file__).resolve().parent.parent)
    root = parser.parse_args().root.resolve()
    if not root.is_dir():
        parser.error(f'not a directory: {root}')
    pages, count, errors = check(root)
    for error in errors:
        print(error)
    print(f'{pages} HTML files, {count} local references, {len(errors)} broken')
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
