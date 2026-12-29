"""Fetch pinned course inputs. Requires Python 3.12, standard library only."""
import argparse, hashlib, json, time
from pathlib import Path
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parents[1]
sources = json.loads((root/'data/sources.json').read_text('utf-8-sig'))

def valid(file, info):
    if not file.is_file() or file.stat().st_size != info['bytes']:
        return False
    with file.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest() == info['sha256']

def fetch(ds, name, info, folder):
    folder.mkdir(parents=True,exist_ok=True)
    dest = folder/name
    if valid(dest, info):
        print('Verified', name)
        return
    if dest.exists():
        raise ValueError(f'Back up the different local file first: {dest}')
    tmp = dest.with_suffix(dest.suffix+'.part')
    size = info['bytes']
    url = sources[ds]['mirror']
    if name == 'source-url.txt':
        tmp.write_bytes((url+'\r\n').encode())
    else:
        if ds=='junyi':
            url = url.replace('/tree/','/resolve/')+'/'+name
        if tmp.exists() and tmp.stat().st_size >= size and not valid(tmp,info):
            tmp.write_bytes(b'')
        failures = 0
        while not tmp.exists() or tmp.stat().st_size < size:
            offset = tmp.stat().st_size if tmp.exists() else 0
            end = min(offset + 16*1024**2,size)-1
            headers = {'Accept-Encoding':'identity','User-Agent':'Zhijing-Course/1.0'}
            if ds=='junyi' or offset:
                headers['Range'] = f'bytes={offset}-{end}'
            link = url if failures%2==0 else url.replace('huggingface.co','hf-mirror.com')
            try:
                with urlopen(Request(link,headers=headers),timeout=90) as r:
                    if r.status==206:
                        if r.headers.get('Content-Range') != f'bytes {offset}-{end}/{size}':
                            raise IOError('Unexpected byte range')
                    elif r.status==200:
                        offset,end=0,size-1
                    else:
                        raise IOError(r.status)
                    with tmp.open('ab' if offset else 'wb') as out:
                        while offset<=end:
                            chunk = r.read(min(1024**2,end-offset+1))
                            if not chunk:raise IOError('Interrupted transfer')
                            out.write(chunk)
                            offset+=len(chunk)
                failures=0
                print(name, f'{offset/size:.1%}',flush=True)
            except OSError as err:
                failures+=1
                if failures>=6:raise
                print('Retrying',name,str(err)[:90])
                time.sleep(2*failures)
    if not valid(tmp,info):
        raise IOError(f'SHA-256 mismatch. Rerun downloader: {name}')
    tmp.replace(dest)
    print('Verified',name)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('dataset',choices=['all','assist09','junyi'],nargs='?',default='all')
    cli.add_argument('--output',type=Path,default=root/'data/raw')
    args=cli.parse_args()
    for ds in ('assist09','junyi'):
        if args.dataset in ('all',ds):
            for name, info in sources[ds]['files'].items():
                fetch(ds,name,info,args.output/ds)
    print('All requested files verified.')
