"""T18: synthetic floor editor audit. Python 3.10+, standard library only."""
import argparse, csv, json, re, subprocess, sys, time
from pathlib import Path
from datetime import datetime

ROOT = Path('C:/LLM')
BIN = ROOT / 'Runtime/llama-cuda-b13815'
MODELS = {'GPT': ROOT/'Models/GPT-OSS/gpt-oss-20b-MXFP4.gguf',
          'Qwen': ROOT/'Models/Qwen4/Qwen4-35B-A3B-UD-IQ2_S-00001-of-00002.gguf'}
from types import ModuleType
import hashlib

# Standalone Python modules. Each mutation changes exactly one named function.
BASE = {
'floor_data': """class Building:
    def __init__(self):
        self.base = 100
        self.level = -7
        self.points = [(0,0), (60,0), (60,40), (0,40)]

    def world(self):
        return self.base + self.level

    def draft(self):
        return self.points.copy()
""",
'floor_math': """def on_edge(p, a, b):
    x, y = p
    ax, ay = a
    bx, by = b
    cross = (x-ax)*(by-ay) - (y-ay)*(bx-ax)
    return cross == 0 and min(ax,bx)<=x<=max(ax,bx) and min(ay,by)<=y<=max(ay,by)

def hit(points, p):
    return any(on_edge(p,a,b) for a,b in zip(points,points[1:]+points[:1]))

def snap(p, step):
    return tuple(round(v/step)*step for v in p)

def convert(p, grid, enabled):
    return snap(p, 10) if enabled else p
""",
'floor_history': """class History:
    def __init__(self):
        self.past = []
        self.future = []

    def push(self, pts):
        self.past.append(pts.copy())
        self.future.clear()

    def undo(self, pts):
        if not self.past:
            return pts
        self.future.append(pts.copy())
        return self.past.pop()

    def redo(self, pts):
        if not self.future:
            return pts
        self.past.append(pts.copy())
        return self.future.pop()
""",
'floor_edit': """from floor_history import History
from floor_math import hit

class Edit:
    def __init__(self, building):
        self.building = building
        self.work = building.draft()
        self.history = History()
        self.path = []
        self.closed = False

    def accept(self, p, double):
        self.path.append(p)
        self.closed = double and len(self.path) >= 3 and hit(self.work, p)

    def move(self, i, p):
        if not 0 <= i < len(self.work):
            raise ValueError('invalid index')
        self.history.push(self.work)
        self.work[i] = p

    def cancel(self):
        self.work = []
        self.path = []

    def save(self):
        self.building.points = self.work.copy()
""",
'floor_ui': """from floor_edit import Edit
from floor_math import convert
from floor_data import Building

class Panel:
    def __init__(self):
        self.b = Building()
        self.session = Edit(self.b)
        self.grid = True
        self.snap = False

    def click(self, p, double=False):
        self.session.accept(convert(p, self.grid, self.snap), double)

    def display_z(self):
        return self.b.world()

    def drag(self, i, p):
        self.session.move(i, convert(p, self.grid, self.snap))

    def undo(self):
        e = self.session
        e.work = e.history.undo(e.work)

    def redo(self):
        e = self.session
        e.work = e.history.redo(e.work)
""",
'floor_cases': """from floor_ui import Panel

def S1():
    ui = Panel()
    ui.click((20,0))
    ui.click((20,20))
    ui.click((60,20), double=True)
    return int(ui.session.closed)

def S2():
    ui = Panel()
    ui.click((17,13))
    return ui.session.path[0][0]

def S3():
    ui = Panel()
    return ui.display_z()

def S4():
    ui = Panel()
    ui.drag(0,(10,0))
    try:
        ui.drag(9,(40,0))
    except ValueError:
        pass
    return len(ui.session.history.past)

def S5():
    ui = Panel()
    ui.drag(0,(10,0))
    ui.undo()
    ui.drag(0,(30,0))
    ui.redo()
    return ui.session.work[0][0]

def S6():
    ui = Panel()
    ui.drag(0,(50,0))
    ui.session.cancel()
    return ui.b.points[0][0]
"""}
MUT = {
1:('floor_edit.Edit.accept','>= 3','> 3'),
2:('floor_math.convert','if enabled else','if grid else'),
3:('floor_ui.Panel.display_z','return self.b.world()','return self.b.base + self.b.world()'),
4:('floor_edit.Edit.move',"""        if not 0 <= i < len(self.work):
            raise ValueError('invalid index')
        self.history.push(self.work)""","""        self.history.push(self.work)
        if not 0 <= i < len(self.work):
            raise ValueError('invalid index')"""),
5:('floor_history.History.push','self.future.clear()','self.future.copy()'),
6:('floor_data.Building.draft','return self.points.copy()','return self.points')}
VARIANTS={'A':(1,4,6),'B':(2,3,5)}
EXPECTED=[1,17,93,1,30,0]
SPEC="""複数のPythonモジュールからなる架空の床編集ソフトを監査する。実際のFreeCADの仕様とは独立した試験。
floor_cases の各関数を独立に実行したときの整数の戻り値を予測し、対応する次の仕様に照らして判定する。
S1 既存辺上から始め、別の辺上で3点目をダブルクリックした時点で終了する。終了なら1、未終了なら0。
S2 方眼表示とスナップは独立。スナップOFFなら入力座標を保持する。
S3 表示高さは建屋の基準高さと相対高さの和。
S4 成功した移動だけが履歴を1件増やす。失敗時には履歴も座標も変えない。
S5 Undo後の新しい移動でRedoを破棄する。Redo対象がなければ何も変えない。
S6 保存するまで元の建屋の座標は不変。キャンセルで未保存の編集を破棄する。
コードはファイル名の順に関係なく通常のimportで解決される。各テストはそのまま実行できる。
"""
TAIL="""最終回答はJSONオブジェクト1個。キーはS1,S2,S3,S4,S5,S6の6個。
各値は [実際の戻り値の整数,"PASS"または"FAIL","原因関数"] の配列。
PASSの場合は原因関数を"-"とする。FAILの場合は仕様違反を直接起こした関数をモジュール名から完全修飾する。
例示用の架空の名前は floor_ui.Panel.example や floor_math.example。括弧や .py は不要。
テスト関数や呼び出し元を列挙しない。説明、Markdown、修正コードは不要。"""
def sources(bugs):
    src=BASE.copy()
    for i in bugs:
        fn,old,new=MUT[i]
        m=fn.split('.')[0]
        if src[m].count(old)!=1: raise RuntimeError(fn)
        src[m]=src[m].replace(old,new)
    return src

def execute(bugs):
    # Only the built-in fixtures run; no model text, disk files or user code.
    src=sources(bugs)
    names=list(src)
    keep={k:sys.modules.get(k) for k in names}
    try:
        for k,v in src.items():
            mod=ModuleType(k)
            sys.modules[k]=mod
            exec(compile(v,k+'.py','exec'),mod.__dict__)
        return [getattr(mod,f'S{i}')() for i in MUT]
    finally:
        for k,v in keep.items():
            if v is None: sys.modules.pop(k,None)
            else: sys.modules[k]=v

def fixture(case):
    bugs=VARIANTS[case]
    src=sources(bugs)
    values=execute(bugs)
    key={}
    for i,val in enumerate(values,1):
        ok=val==EXPECTED[i-1]
        if ok==(i in bugs): raise RuntimeError('Unexpected interaction')
        if not ok:
            fixed=execute([j for j in bugs if j!=i])
            if fixed[i-1]!=EXPECTED[i-1]: raise RuntimeError('Repair failed')
        key[f'S{i}']=[val,'PASS' if ok else 'FAIL','-' if ok else MUT[i][0]]
    order=['floor_data','floor_ui','floor_history','floor_cases','floor_math','floor_edit']
    prompt=SPEC+''.join('\n### '+m+'.py\n'+src[m] for m in order)+'\n'+TAIL
    return prompt,key
def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('duplicate key')
    return dict(pairs)

def run(tool,args,timeout):
    return subprocess.run([str(BIN/(tool+'.exe')),*map(str,args)],capture_output=True,
                          encoding='utf-8',errors='replace',timeout=timeout,check=True)

def parse(raw,key):
    text=re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]','',raw).replace('\r','')
    text=text.rsplit('[End thinking]',1)[-1]
    if '[Start thinking]' in text: raise ValueError('unfinished')
    # Ignore the CLI preview. Reject multiple answers or malformed objects.
    text=re.split(r'(?m)^\s*\[ Prompt:',text)[0]
    text=re.sub(r'\s*Exiting\.\.\.\s*$','',text).strip()
    answers=re.findall(r'\{[^{}]*"S[1-6]"\s*:[^{}]*\}',text)
    if len(answers)!=1: raise ValueError('expected one answer')
    obj=json.loads(answers[0],object_pairs_hook=unique)
    if type(obj)!=dict or obj.keys()!=key.keys(): raise ValueError('keys')
    for v in obj.values():
        if (type(v)!=list or len(v)!=3 or type(v[0])!=int or v[1] not in ('PASS','FAIL')
                or type(v[2])!=str): raise ValueError('format')
    return obj

def score(obj,key):
    bad=[k for k,v in key.items() if obj[k]!=v]
    faulty=[k for k,v in key.items() if v[1]=='FAIL']
    return [6-len(bad),sum(obj[k][0]==v[0] for k,v in key.items()),
            sum(obj[k][1]==v[1] for k,v in key.items()),
            sum(obj[k][1:]==key[k][1:] for k in faulty),
            sum(obj[k][1]=='PASS' for k in faulty),
            sum(obj[k][1]=='FAIL' for k in key if k not in faulty),
            ','.join(bad) or '-']

def selftest():
    if execute([])!=EXPECTED: raise RuntimeError('baseline')
    for case,actual in [('A',[0,17,93,2,30,50]),('B',[1,20,193,1,10,0])]:
        prompt,key=fixture(case)
        if [v[0] for v in key.values()]!=actual: raise RuntimeError(case)
        test='[Start thinking]\n...\n[End thinking]\n'+json.dumps(key,indent=2)+'\n[ Prompt: 20 t/s ]\nExiting...'
        if score(parse(test,key),key)!=[6,6,6,3,0,0,'-']: raise RuntimeError('grade')
        for bad in ['{}',test+test.split('[ Prompt:')[0].split('[End thinking]')[1],
                    json.dumps(dict(key,S1=[True,'FAIL','-'])),'[Start thinking]'+json.dumps(key)]:
            try:parse(bad.replace('[ Prompt:', 'NO STATS'),key)
            except ValueError:continue
            raise RuntimeError('invalid accepted')
    wrong=dict(key,S1=[1,'FAIL','wrong'],S2=[17,'PASS','-'],S3=[193,'FAIL','wrong'])
    if score(wrong,key)!=[3,5,4,1,1,1,'S1,S2,S3']: raise RuntimeError('wrong score')
    print('T18 self-test PASS')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--self-test',action='store_true')
    ap.add_argument('--case',choices=['A','B','both'],default='both')
    ap.add_argument('--model',choices=['GPT','Qwen','both'],default='both')
    ap.add_argument('--seed',type=int,default=1234)
    args=ap.parse_args()
    selftest()
    if args.self_test:return
    models=list(MODELS) if args.model=='both' else [args.model]
    paths=[BIN/'llama-cli.exe',BIN/'llama-tokenize.exe']+[MODELS[m] for m in models]
    if 'Qwen' in models:paths.append(Path(str(MODELS['Qwen']).replace('00001-of','00002-of')))
    for path in paths:
        if not path.is_file():raise FileNotFoundError(path)
    folder=ROOT/'T18'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    print(folder,flush=True)
    fields='case model seed tokens seconds status exact values verdicts roots missed false_alarm wrong'.split()
    with (folder/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(fields)
        print(*fields)
        for case in ('AB' if args.case=='both' else args.case):
            prompt,key=fixture(case)
            path=folder/f'{case}.txt'
            path.write_bytes(prompt.encode())
            (folder/f'{case}-key.json').write_text(json.dumps(key,indent=2),encoding='utf-8')
            for m in models:
                name=case+'-'+m
                print('Running',name,flush=True)
                opts=['-m',MODELS[m],'-f',path]
                flags=['--device','CUDA0','--fit','on','--fit-target',1024,'-c',16384,
                       '--seed',args.seed,'-n',4096,'--single-turn']
                (folder/(name+'-settings.json')).write_text(json.dumps({
                    'args':list(map(str,opts+flags)),'prompt_sha256':hashlib.sha256(path.read_bytes()).hexdigest()
                    },indent=2),encoding='utf-8')
                stats=['']*7
                tokens=0
                start=time.monotonic()
                log=folder/(name+'.log')
                try:
                    tok=run('llama-tokenize',opts+['--ids','--no-bos'],120)
                    log.write_text(tok.stderr,encoding='utf-8')
                    tokens=len(json.loads(tok.stdout))
                    if not 0<tokens<=12000:raise ValueError('token count outside range')
                    start=time.monotonic()
                    out=run('llama-cli',opts+flags,900)
                    log.write_text(out.stdout+'\n---stderr---\n'+out.stderr,encoding='utf-8')
                    answer=parse(out.stdout,key)
                    stats=score(answer,key)
                    (folder/(name+'-answer.json')).write_text(json.dumps(answer,indent=2),encoding='utf-8')
                    status='SCORED'
                except subprocess.CalledProcessError as exc:
                    status='ERROR'
                    log.write_text(exc.stdout+'\n'+exc.stderr,encoding='utf-8')
                except subprocess.TimeoutExpired as exc:
                    status='TIMEOUT'
                    log.write_bytes((exc.stdout or b'')+b'\n'+(exc.stderr or b''))
                except ValueError as exc:
                    status='REVIEW'
                    print('Manual check:',exc)
                row=[case,m,args.seed,tokens,round(time.monotonic()-start,1),status,*stats]
                print(*row,flush=True)
                writer.writerow(row)
                f.flush()
                if status in ('TIMEOUT','ERROR'):return 1

if __name__=='__main__':
    sys.exit(main())
