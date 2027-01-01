"""T19 | Python 3.10+ | Local code generation benchmark for llama-cli."""
import argparse, csv, json, re, subprocess, sys, time
from pathlib import Path
from datetime import datetime

ROOT = Path('C:/LLM')
BIN = ROOT / 'Runtime/llama-cuda-b13815'
MODELS = {'GPT': ROOT/'Models/GPT-OSS/gpt-oss-20b-MXFP4.gguf',
          'Qwen': ROOT/'Models/Qwen4/Qwen4-35B-A3B-UD-IQ2_S-00001-of-00002.gguf'}
import ast, operator as op
from itertools import chain, islice

TASKS={
'A':"""床の凹凸編集で終点を受理する関数
def finish(count, double, ax, ay, bx, by, x, y):
count は今回のクリックを含む点数(int)、double はダブルクリックか(bool)。
座標はすべて整数。候補点P=(x,y)、対象辺の両端A=(ax,ay)、B=(bx,by)。
次の全条件を満たすときだけ True、それ以外は False を返す（必ずbool型）。
・3点以上かつダブルクリック。
・対象辺の長さはゼロでない。
・Pは線分AB上に厳密にある。両端を含む。延長上は不可。斜めの辺もある。
座標は負数も許可。整数演算だけで判定。""",
'B':"""床の頂点のX座標を編集する純粋関数
def edit(x, past, future, action, value):
状態は (x, past, future) で x は現在の整数座標、past と future は整数のタプルで右端が最新、各最大3件。
action は文字列。value は整数で move だけに使用。必ず更新後の状態を3要素のタプルで返す。
・'move' は value が -100 以上100以下で現在値と異なる時だけ有効。旧xをpast右端に積み、新しいxをvalueとしfutureを空にする。
・'undo' はpastがあれば右端を取り出してxに戻し、旧xをfuture右端に積む。
・'redo' はfutureがあれば右端を取り出してxに戻し、旧xをpast右端に積む。
・履歴を積むときは最新3件だけを残す。
・無効な移動、同値への移動、履歴不足、未知のactionでは状態全体を変えない。"""}
RULES="""
Python 3で指定した関数1個だけを実装してください。引数名と順序を厳守。
採点器はPythonの限定構文を解釈します。使用可能なのは次だけです。
整数、真偽値、文字列、タプル、単純な変数代入、タプル展開代入、if/elif/else、return、条件式、
比較(== != < <= > >=)、and/or/not、整数の + - *、タプルの +、添字とスライス、len/min/max/abs/bool。
型注釈、デフォルト引数、import、属性やメソッド、リスト、拡張代入、ループ、例外、テスト、説明を含めないこと。
最終回答は python のコードフェンス1個だけ。"""
SIG={'A':('finish','count double ax ay bx by x y'),'B':('edit','x past future action value')}
# Explicit examples are private to the harness. Never pass them to llama-cli.
CASES={'A':[
('third',(3,True,0,0,60,0,20,0),True),
('second',(2,True,0,0,60,0,20,0),False),
('single',(4,False,0,0,0,8,0,4),False),
('vertical',(5,True,1,6,1,-2,1,0),True),
('start',(3,True,7,9,-1,3,7,9),True),
('end',(3,True,7,9,-1,3,-1,3),True),
('extension',(3,True,0,0,3,3,4,4),False),
('before',(4,True,1,5,1,9,1,3),False),
('degenerate',(3,True,2,2,2,2,2,2),False),
('diagonal',(4,True,6,-3,-6,3,2,-1),True),
('off_line',(3,True,6,-3,-6,3,2,0),False),
('precision',(3,True,0,0,10**10,10**10,10**10-1,10**10),False)],
'B':[
('move',(0,(),(),'move',-5),(-5,(0,),())),
('lower',(4,(1,),(8,),'move',-100),(-100,(1,4),())),
('upper',(4,(1,),(8,),'move',100),(100,(1,4),())),
('invalid',(4,(1,),(8,),'move',101),(4,(1,),(8,))),
('same',(4,(1,),(8,),'move',4),(4,(1,),(8,))),
('undo',(4,(1,3),(8,),'undo',0),(3,(1,),(8,4))),
('redo',(4,(1,),(8,6),'redo',0),(6,(1,4),(8,))),
('empty_undo',(4,(),(8,),'undo',0),(4,(),(8,))),
('empty_redo',(4,(1,),(),'redo',0),(4,(1,),())),
('unknown',(4,(1,),(8,),'save',1),(4,(1,),(8,))),
('cap',(4,(1,2,3),(8,),'move',0),(0,(2,3,4),())),
('branch',[(0,(),()),('move',5),('move',7),('undo',0),('move',-101),('redo',0),('undo',0),('move',9),('redo',0)],(9,(0,5),()))]}
class Review(Exception):pass
class Returned(Exception):pass
OPS={ast.Add:op.add,ast.Sub:op.sub,ast.Mult:op.mul,ast.Eq:op.eq,ast.NotEq:op.ne,
     ast.Gt:op.gt,ast.Lt:op.lt,ast.GtE:op.ge,ast.LtE:op.le,ast.USub:op.neg,ast.UAdd:op.pos,ast.Not:op.not_}
FUN={'len':len,'min':min,'max':max,'abs':abs,'bool':bool}
ALLOWED=(ast.Assign,ast.If,ast.Return,ast.Name,ast.Constant,ast.Tuple,ast.Load,ast.Store,ast.IfExp,
         ast.BoolOp,ast.And,ast.Or,ast.UnaryOp,ast.BinOp,ast.Compare,ast.Call,ast.Subscript,ast.Slice,*OPS)
def check(v):
    if type(v) is int and v.bit_length()<256:return v
    if type(v) is bool or (type(v) is str and len(v)<128):return v
    if type(v) is tuple and len(v)<=32 and sum(islice(leaves(v),81))<=80:return v
    raise Review('value outside subset')
def leaves(v):
    yield 1
    if type(v) is tuple:
        for item in v:
            for _ in leaves(item):yield 1
def parse(task,src):
    if len(src)>12000:raise Review('length')
    tree=ast.parse(src)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):raise Review('extra definitions')
    fn=tree.body[0]
    name,params=SIG[task]
    args=fn.args
    if fn.name!=name or [a.arg for a in args.args]!=params.split():raise Review('signature')
    if (args.defaults or args.posonlyargs or args.vararg or args.kwarg or args.kwonlyargs or fn.decorator_list
        or fn.returns or getattr(fn,'type_params',[]) or any(a.annotation for a in args.args)):raise Review('signature extras')
    nodes=list(chain.from_iterable(ast.walk(stmt) for stmt in fn.body))
    if len(nodes)>800:raise Review('too many nodes')
    for n in nodes:
        if not isinstance(n,ALLOWED):raise Review(type(n).__name__)
        if isinstance(n,ast.Call) and (not isinstance(n.func,ast.Name) or n.func.id not in FUN or n.keywords):raise Review('call')
        if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store) and n.id in FUN:raise Review('shadow')
        if isinstance(n,ast.Constant):check(n.value)
    return fn

# No eval, exec, imports or method dispatch on model-supplied source.
def interpret(fn,args):
    env=dict(zip((a.arg for a in fn.args.args),args))
    def val(n):
        if isinstance(n,ast.Name):return env[n.id]
        if isinstance(n,ast.Constant):return n.value
        if isinstance(n,ast.Tuple):return check(tuple(map(val,n.elts)))
        if isinstance(n,ast.Compare):
            x=val(n.left)
            for kind,right in zip(n.ops,n.comparators):
                y=val(right)
                if not OPS[type(kind)](x,y):return False
                x=y
            return True
        if isinstance(n,ast.UnaryOp):return check(OPS[type(n.op)](val(n.operand)))
        if isinstance(n,ast.BinOp):
            a,b=val(n.left),val(n.right)
            if isinstance(n.op,ast.Mult) and not (isinstance(a,int) and isinstance(b,int)):raise Review('sequence multiply')
            return check(OPS[type(n.op)](a,b))
        if isinstance(n,ast.IfExp):return val(n.body if val(n.test) else n.orelse)
        if isinstance(n,ast.BoolOp):
            for item in n.values:
                v=val(item)
                if bool(v)==isinstance(n.op,ast.Or):break
            return v
        if isinstance(n,ast.Subscript):
            s=n.slice
            k=slice(*(val(x) if x else None for x in (s.lower,s.upper,s.step))) if isinstance(s,ast.Slice) else val(s)
            return check(val(n.value)[k])
        if isinstance(n,ast.Call):return check(FUN[n.func.id](*map(val,n.args)))
        raise Review('expression')
    def assign(t,v):
        if isinstance(t,ast.Name):env[t.id]=v
        elif isinstance(t,ast.Tuple):
            for a,b in zip(t.elts,v,strict=True):assign(a,b)
        else:raise Review('assignment')
    def block(stmts):
        for s in stmts:
            if isinstance(s,ast.Return):raise Returned(val(s.value) if s.value else None)
            if isinstance(s,ast.If):block(s.body if val(s.test) else s.orelse)
            elif isinstance(s,ast.Assign):
                v=val(s.value)
                for t in s.targets:assign(t,v)
            else:raise Review('statement')
    try:block(fn.body)
    except Returned as r:return r.args[0]

def equal(a,b):
    if type(a)!=type(b):return False
    if isinstance(b,tuple):return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b
def grade(task,src):
    fn=parse(task,src)
    failures={}
    for label,args,want in CASES[task]:
        try:
            if isinstance(args,list):
                got=args[0]
                for event in args[1:]:
                    if not isinstance(got,tuple) or len(got)!=3:raise ValueError('state')
                    got=interpret(fn,got+event)
            else:got=interpret(fn,args)
            if not equal(got,want):failures[label]=f'{got!r} != {want!r}'
        except (ValueError,KeyError,TypeError,IndexError,OverflowError) as e:
            failures[label]=type(e).__name__
    return failures
REF={'A':'''def finish(count, double, ax, ay, bx, by, x, y):
    if count < 3 or not double or (ax,ay)==(bx,by):
        return False
    return (x-ax)*(by-ay)==(y-ay)*(bx-ax) and min(ax,bx)<=x<=max(ax,bx) and min(ay,by)<=y<=max(ay,by)
''','B':'''def edit(x, past, future, action, value):
    if action == "move" and -100<=value<=100 and x!=value:
        return value,(past+(x,))[-3:],()
    elif action == "undo" and past:
        return past[-1],past[:-1],(future+(x,))[-3:]
    elif action == "redo" and future:
        return future[-1],(past+(x,))[-3:],future[:-1]
    return x,past,future
'''}
def extract(raw):
    body=re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]','',raw).replace('\r','')
    body=body.rsplit('[End thinking]',1)[-1]
    if '[Start thinking]' in body:raise Review('unfinished')
    blocks=re.findall(r'(?ims)^[ \t]*```(?:python|py)?[ \t]*\n(.*?)^[ \t]*```[ \t]*$',body)
    if len(blocks)!=1:raise Review('expected one code block')
    return blocks[0]
def selftest():
    for t,s in REF.items():
        code=extract('[Start thinking]\n...\n[End thinking]\n```python\n'+s+'```\nExiting...')
        if grade(t,code):raise RuntimeError(grade(t,code))
    for t,old,new,failed in [('A','< 3','< 4','third'),('A','or (ax,ay)==(bx,by)','','degenerate'),
                              ('B','[-3:],()','[-3:],future','branch'),('B','<=100','<100','upper'),
                              ('B','[-3:]','[:]','cap')]:
        if failed not in grade(t,REF[t].replace(old,new)):raise RuntimeError(failed)
    for tail in ['    import sys','    return open("file")','    return x.__class__','    while True: pass']:
        try:grade('B',REF['B']+tail)
        except Review:continue
        raise RuntimeError('unexpected acceptance')
    print('T19 self-test PASS')
def run(tool,args,timeout):
    return subprocess.run([str(BIN/(tool+'.exe')),*map(str,args)],capture_output=True,
                          encoding='utf-8',errors='replace',timeout=timeout,check=True)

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
    paths=[BIN/'llama-cli.exe']+[MODELS[m] for m in models]
    if 'Qwen' in models:paths.append(Path(str(MODELS['Qwen']).replace('00001-of','00002-of')))
    for path in paths:
        if not path.is_file():raise FileNotFoundError(path)
    folder=ROOT/'T19'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    print(folder,flush=True)
    fields='case model seed seconds status passed total failed'.split()
    with (folder/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(fields)
        print(*fields)
        for t in ('AB' if args.case=='both' else args.case):
            path=folder/f'{t}.txt'
            path.write_bytes((TASKS[t]+RULES).encode())
            for m in models:
                name=t+'-'+m
                print('Running',name,flush=True)
                flags=['-m',MODELS[m],'-f',path,'--device','CUDA0','--fit','on','--fit-target',1024,
                       '-c',16384,'--seed',args.seed,'-n',4096,'--single-turn']
                log=folder/(name+'.log')
                passed='-'
                detail='-'
                start=time.monotonic()
                try:
                    out=run('llama-cli',flags,900)
                    log.write_text(out.stdout+'\n---stderr---\n'+out.stderr,encoding='utf-8')
                    code=extract(out.stdout)
                    (folder/(name+'.py.txt')).write_text(code,encoding='utf-8')
                    failures=grade(t,code)
                    passed=len(CASES[t])-len(failures)
                    detail=','.join(failures) or '-'
                    (folder/(name+'-failures.json')).write_text(json.dumps(failures,indent=2),encoding='utf-8')
                    status='SCORED'
                except subprocess.CalledProcessError as exc:
                    status='ERROR'
                    log.write_text(exc.stdout+'\n'+exc.stderr,encoding='utf-8')
                except subprocess.TimeoutExpired as exc:
                    status='TIMEOUT'
                    log.write_bytes((exc.stdout or b'')+b'\n'+(exc.stderr or b''))
                except SyntaxError as exc:
                    status='SYNTAX'
                    detail=f'line {exc.lineno}'
                except (Review,RecursionError) as exc:
                    status='REVIEW'
                    detail=str(exc)
                row=[t,m,args.seed,round(time.monotonic()-start,1),status,passed,len(CASES[t]),detail]
                print(*row,flush=True)
                writer.writerow(row)
                f.flush()
                if status in ('ERROR','TIMEOUT'):return 1
if __name__=='__main__':
    sys.exit(main())
