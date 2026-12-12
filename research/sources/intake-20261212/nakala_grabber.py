#!/usr/bin/env python3
"""Download public NAKALA collection files, preserving provenance and hashes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

API = 'https://api.nakala.fr'
DEFAULT = '10.34847/nkl.93ee3ts1'


def doi(value):
    value = value.removeprefix('https://nakala.fr/collection/').removeprefix('https://doi.org/').strip('/')
    if not re.fullmatch(r'\d+(?:\.\d+)?/[A-Za-z0-9._-]+', value):
        raise ValueError(f'Invalid NAKALA identifier: {value!r}')
    return value


def safe_name(value):
    name = re.sub(r'[^A-Za-z0-9._-]', '_', value)[:150].strip('.')
    return name or 'file'


def digest(path, algorithm):
    h = hashlib.new(algorithm)
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.part')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def request(path, accept):
    for attempt in range(5):
        try:
            time.sleep(0.25)
            return urlopen(Request(API + path, headers={'Accept': accept, 'User-Agent': 'VRS-public-corpus-fetch/1.0'}), timeout=90)
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise
            retry = exc.headers.get('Retry-After', '')
            delay = max(2 ** attempt, int(retry)) if retry.isdigit() else 2 ** attempt
            time.sleep(delay)
        except (URLError, TimeoutError):
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def get_json(path):
    with request(path, 'application/json') as response:
        return json.load(response)


def records(obj):
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for key in ('data', 'datas', 'items', 'results', 'payload', 'hydra:member'):
            if key in obj:
                return records(obj[key])
    raise ValueError('Unrecognized collection response; refusing silent truncation')


def identifiers(collection, fetch=get_json):
    seen = set()
    for page in range(1, 10001):
        obj = fetch('/collections/' + quote(collection, safe='/') + '/datas?' + urlencode({'page': page, 'limit': 100}))
        rows = records(obj)
        if not rows:
            if not seen:
                raise ValueError('Collection returned no records')
            return
        fresh = []
        for row in rows:
            ident = doi(row if isinstance(row, str) else row['identifier'])
            if ident not in seen:
                seen.add(ident)
                fresh.append(ident)
        if not fresh:
            raise ValueError('Repeated page: pagination could not be verified')
        yield from fresh
        if isinstance(obj, dict):
            total = obj.get('total', obj.get('totalItems', obj.get('hydra:totalItems')))
            if isinstance(total, int) and len(seen) == total:
                return
    raise ValueError('Pagination safety limit reached')


def verified(path, sha, size):
    return path.is_file() and (size is None or path.stat().st_size == size) and digest(path, 'sha1') == sha


def download(ident, file, folder):
    sha = file['sha1'].lower()
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        raise ValueError('Invalid file SHA-1')
    size = int(file['size']) if file.get('size') is not None else None
    dest = folder / (sha + '_' + safe_name(file['name']))
    url = '/data/' + quote(ident, safe='/') + '/' + sha
    if not verified(dest, sha, size):
        if dest.exists():
            raise ValueError(f'Existing file differs; move it aside: {dest}')
        tmp = dest.with_suffix(dest.suffix + '.part')
        with request(url, '*/*') as response, tmp.open('wb') as out:
            for block in iter(lambda: response.read(1024 * 1024), b''):
                out.write(block)
        if not verified(tmp, sha, size):
            raise ValueError(f'Download integrity failure: {dest.name}')
        tmp.replace(dest)
    return {'identifier': ident, 'name': file['name'], 'path': dest.name, 'url': API + url,
            'bytes': dest.stat().st_size, 'sha1': sha, 'sha256': digest(dest, 'sha256')}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--collection', default=DEFAULT)
    p.add_argument('--out', type=Path, default=Path('BFM2022'))
    p.add_argument('--all-files', action='store_true', help='also download non-XML attachments')
    p.add_argument('--list-only', action='store_true')
    p.add_argument('--zip', action='store_true', help='create a ZIP after a complete download')
    a = p.parse_args()
    collection = doi(a.collection)
    a.out.mkdir(parents=True, exist_ok=True)
    manifest = {'collection': collection, 'complete': False, 'list_only': a.list_only, 'datasets': [], 'errors': []}
    target = a.out / 'manifest.json'
    save_json(target, manifest)
    try:
        ids = list(identifiers(collection))
        manifest['identifiers'] = ids
        for i, ident in enumerate(ids, 1):
            print(f'[{i}/{len(ids)}] {ident}', flush=True)
            folder = a.out / ident.replace('/', '_')
            folder.mkdir(exist_ok=True)
            item = {'identifier': ident, 'files': [], 'skipped': []}
            manifest['datasets'].append(item)
            try:
                meta = get_json('/datas/' + quote(ident, safe='/'))
                save_json(folder / 'metadata.json', meta)
                files = meta.get('files')
                if files is None:
                    files = records(get_json('/datas/' + quote(ident, safe='/') + '/files'))
                for file in files:
                    name = file['name'].lower()
                    if not a.all_files and not (name.endswith(('.xml', '.tei')) or 'xml' in str(file.get('mime_type') or '').lower()):
                        item['skipped'].append(file)
                        continue
                    if a.list_only:
                        item['files'].append(file)
                    else:
                        item['files'].append(download(ident, file, folder))
            except Exception as exc:
                manifest['errors'].append({'identifier': ident, 'error': str(exc)})
            save_json(target, manifest)
        manifest['complete'] = not manifest['errors'] and any(x['files'] for x in manifest['datasets'])
    except Exception as exc:
        manifest['errors'].append({'error': str(exc)})
    finally:
        save_json(target, manifest)
    print(f'Manifest: {target}; complete={manifest["complete"]}')
    if manifest['complete'] and a.zip and not a.list_only:
        archive = shutil.make_archive(str(a.out.resolve()), 'zip', root_dir=a.out.resolve().parent, base_dir=a.out.name)
        print(f'ZIP: {archive}')
    return 0 if manifest['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
