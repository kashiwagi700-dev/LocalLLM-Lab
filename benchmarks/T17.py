"""T17: Python 3.10+, no network or external packages. Run python T17.py --help."""
import argparse, csv, json, re, subprocess, sys, time
from pathlib import Path
from datetime import datetime

ROOT = Path('C:/LLM')
BIN = ROOT / 'Runtime/llama-cuda-b13815'
MODELS = {'GPT': ROOT/'Models/GPT-OSS/gpt-oss-20b-MXFP4.gguf',
          'Qwen': ROOT/'Models/Qwen4/Qwen4-35B-A3B-UD-IQ2_S-00001-of-00002.gguf'}
HEAD = """CAD部品管理のPythonコードを監査せよ。実行はできない。各仕様の試験は独立。
S1 複製先は空の階リストから開始する。
S2 基準高さと相対高さの和を絶対高さとする。負の相対高さも許可。
S3 複製後に階を追加しても元の建屋の階数は変わらない。
S4 同一名の建屋を追加・複製しようとしたら拒否し、登録件数は変えない。
S5 移動失敗時には履歴件数を変えない。
S6 削除後は同名を再登録できる。
各試験で得られる実際の整数と仕様適合判定を求めよ。期待値と実測予測を区別すること。
以下は単一ファイル。未使用の部品定義も含む。

"""
A = """class FloorBook:
    def __init__(self):
        self.levels = []

    def clone(self):
        result = FloorBook()
        result.levels = self.levels
        return result

    def absolute(self, base, i):
        return base + self.levels[i]

class Marker:
    def __init__(self):
        self.x = 0
        self.history = []

    def shift(self, axis, value):
        self.history.append(self.x)
        if axis != 0:
            raise ValueError()
        self.x = value

"""
B = """class Block:
    def __init__(self, name, z):
        self.name = name
        self.z = z
        self.book = FloorBook()

    def duplicate(self, name):
        b = Block(name, self.z)
        b.book = self.book.clone()
        return b

    def height(self, i):
        return self.book.absolute(self.z, i)

class Site:
    def __init__(self):
        self.items = {}

    def add(self, b):
        if b.name in self.items:
            raise ValueError()
        self.items[b.name] = b

    def duplicate(self, old, new):
        self.add(self.items[old].duplicate(new))

    def remove(self, name):
        del self.items[name]

"""
C = """def fixture():
    s = Site()
    a = Block("A", 23)
    a.book.levels.extend([-6, 4])
    s.add(a)
    return s, a

def test1():
    s, a = fixture()
    s.duplicate("A", "B")
    return len(s.items["B"].book.levels)

def test2():
    s, a = fixture()
    return a.height(0)

def test3():
    s, a = fixture()
    s.duplicate("A", "B")
    s.items["B"].book.levels.append(9)
    return len(a.book.levels)

def test4():
    s, a = fixture()
    try:
        s.duplicate("A", "A")
    except ValueError:
        return len(s.items)
    return -1

def test5():
    m = Marker()
    m.shift(0, 7)
    try:
        m.shift(2, 3)
    except ValueError:
        pass
    return len(m.history)

def test6():
    s, a = fixture()
    s.remove("A")
    s.add(Block("A", 41))
    return s.items["A"].z
"""
TAIL = """
test1〜test6は順にS1〜S6を検証する。最終回答はJSONオブジェクト1個のみ。
キーはS1からS6まで。値は [実際の戻り値（整数）, "PASS" または "FAIL"]。
説明文、Markdown、修正コードは不要。全6項目を答えること。
"""
def make(n):
    def fill(i):
        return f"""class Fitting{i:04d}:
    def __init__(self, radius={i%43+1}, offset={i%17-8}):
        self.radius = radius
        self.offset = offset

    def bounds(self):
        return self.offset - self.radius, self.offset + self.radius

"""
    left = ''.join(fill(i) for i in range(0,n,2))
    right = ''.join(fill(i) for i in range(1,n,2))
    return A + left + B + right + C

def oracle(n):
    # Execute only immutable source generated above. Never execute model output or prompt files.
    ns = {}
    exec(make(n),ns)
    expected = [0,17,2,1,1,41]
    result = {}
    for i,want in enumerate(expected,1):
        got = ns[f'test{i}']()
        result[f'S{i}'] = [got, 'PASS' if got == want else 'FAIL']
    return result

def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('duplicate key')
    return dict(pairs)

def grade(raw,key):
    body = raw.rsplit('[End thinking]',1)[-1]
    if '[Start thinking]' in body:
        raise ValueError('unfinished')
    body = re.split(r'(?m)^\s*\[ Prompt:',body)[0].strip()
    body = re.sub(r'\s*Exiting\.\.\.\s*$','',body).strip()
    matches = re.findall(r'(?m)^\s*(\{[^{}]*\})\s*$',body)
    if len(matches)!=1:
        raise ValueError('no unique JSON answer')
    obj = json.loads(matches[0],object_pairs_hook=unique)
    if type(obj)!=dict or obj.keys()!=key.keys():
        raise ValueError('keys')
    for v in obj.values():
        if type(v)!=list or len(v)!=2 or type(v[0])!=int or v[1] not in ('PASS','FAIL'):
            raise ValueError('format')
    wrong = [k for k in key if obj[k]!=key[k]]
    return [6-len(wrong), ' '.join(wrong) or '-', sum(obj[k][0]==key[k][0] for k in key),
            sum(v[1]=='PASS' and obj[k][1]=='FAIL' for k,v in key.items()),
            sum(v[1]=='FAIL' and obj[k][1]=='PASS' for k,v in key.items())]

def run(tool,args,timeout):
    return subprocess.run([str(BIN/(tool+'.exe')),*map(str,args)],capture_output=True,
                          encoding='utf-8',errors='replace',timeout=timeout,check=True)

def prepare(folder,target):
    path = folder/f'prompt-{target}.txt'
    n = round((target-900)/65)
    for _ in range(8):
        path.write_bytes((HEAD+make(n)+TAIL).encode())
        counts = {}
        for name,m in MODELS.items():
            out = run('llama-tokenize',['-m',m,'-f',path,'--ids','--no-bos'],120)
            counts[name] = len(json.loads(out.stdout))
        peak = max(counts.values())
        if abs(peak-target)<=target*.03:
            return path,counts,oracle(n)
        n = max(0,n+round((target-peak)*max(n,1)/max(peak-900,100)))
    raise RuntimeError(f'Cannot calibrate {target}: {counts}')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sizes',nargs='+',type=int,choices=[2000,4000,8000,12000],default=[2000,4000,8000,12000])
    ap.add_argument('--prepare-only',action='store_true')
    ap.add_argument('--self-test',action='store_true')
    args=ap.parse_args()
    if args.self_test:
        k=oracle(30)
        assert list(k.values())==[[2,'FAIL'],[17,'PASS'],[3,'FAIL'],[1,'PASS'],[2,'FAIL'],[41,'PASS']]
        assert grade(json.dumps(k),k)[0]==6
        assert grade(json.dumps(dict(k,S1=[0,'PASS'],S2=[17,'FAIL'])),k)==[4,'S1 S2',5,1,1]
        print('PASS')
        return
    for p in [*MODELS.values(),Path(str(MODELS['Qwen']).replace('00001-of','00002-of')),BIN/'llama-tokenize.exe',BIN/'llama-cli.exe']:
        if not p.is_file(): raise FileNotFoundError(p)
    folder=ROOT/'T17'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    print(folder,flush=True)
    with (folder/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('target model tokens seconds status exact wrong values false_alarm missed'.split())
        for target in dict.fromkeys(args.sizes):
            print('Calibrating',target,flush=True)
            path,counts,key=prepare(folder,target)
            print('Body tokens:',counts,flush=True)
            (folder/f'key-{target}.json').write_text(json.dumps(key),encoding='utf-8')
            if args.prepare_only:continue
            for name,m in MODELS.items():
                print('Running',name,target,flush=True)
                start=time.monotonic()
                log=folder/f'{name}-{target}.log'
                stats=['']*5
                try:
                    out=run('llama-cli',['-m',m,'--device','CUDA0','--fit','on','--fit-target',1024,
                        '-c',16384,'--seed',1234,'-n',2048,'--single-turn','-f',path],900)
                    log.write_text(out.stdout+'\n---stderr---\n'+out.stderr,encoding='utf-8')
                    stats=grade(out.stdout,key)
                    status='SCORED'
                except ValueError:
                    status='REVIEW'
                except subprocess.CalledProcessError as e:
                    status='ERROR'
                    log.write_text(e.stdout+'\n'+e.stderr,encoding='utf-8')
                except subprocess.TimeoutExpired:
                    status='TIMEOUT'
                row=[target,name,counts[name],round(time.monotonic()-start,1),status,*stats]
                print(*row,flush=True)
                writer.writerow(row)
                f.flush()
                if status in ('ERROR','TIMEOUT'):return 1
if __name__=='__main__':
    sys.exit(main())
