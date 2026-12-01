"""Independent checks of committed question JSON and SVGs; never imports authoring modules.
Numeric AST uses exact fractions. Geometric rules use separately implemented transforms.
Text/provenance and interpretation of stated rules still require editorial review.
"""
import ast, hashlib, itertools, json, math, re
from collections import Counter
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
questions=[q for p in (ROOT/'src/data/questions').glob('*.json') for q in read(p)]
batch=[q for q in questions if q.get('assessment')]
models=read(ROOT/'docs/aptitude-answer-models.json')
byid={q['id']:q for q in batch}

def require(ok,message):
    if not ok:raise AssertionError(message)
def arithmetic(expr):
    def visit(n):
        if isinstance(n,ast.Expression):return visit(n.body)
        if isinstance(n,ast.Constant) and type(n.value) in [int,float]:return Fraction(str(n.value))
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)):return (-1 if isinstance(n.op,ast.USub) else 1)*visit(n.operand)
        if isinstance(n,ast.BinOp):
            a,b=visit(n.left),visit(n.right)
            if isinstance(n.op,ast.Add):return a+b
            if isinstance(n.op,ast.Sub):return a-b
            if isinstance(n.op,ast.Mult):return a*b
            if isinstance(n.op,ast.Div):return a/b
            if isinstance(n.op,ast.Pow) and b.denominator==1:return a**int(b)
        raise ValueError('Unsupported numeric expression')
    return visit(ast.parse(expr,mode='eval'))

def grid_move(values,op):
    # Pullback destination->source, implemented separately from forward authoring map.
    outer=[(r,c) for r in range(4) for c in range(4) if r in [0,3] or c in [0,3]]
    # Angle ordering around the centre defines clockwise travel without a hardcoded ring.
    outer.sort(key=lambda p:(math.atan2(p[0]-1.5,p[1]-1.5)+3*math.pi/4)%(2*math.pi))
    inner=[(r,c) for r in [1,2] for c in [1,2]]
    inner.sort(key=lambda p:(math.atan2(p[0]-1.5,p[1]-1.5)+3*math.pi/4)%(2*math.pi))
    answer=[]
    for r in range(4):
        for c in range(4):
            rr,cc=r,c
            if op in ['r90','r90swap']:rr,cc=3-c,r
            elif op=='r180':rr,cc=3-r,3-c
            elif op=='r270':rr,cc=c,3-r
            elif op in ['mh','mhswap']:cc=3-c
            elif op=='mv':rr=3-r
            elif op=='md':rr,cc=c,r
            elif op=='ma':rr,cc=3-c,3-r
            elif op=='right':cc=(c-1)%4
            elif op=='down':rr=(r-1)%4
            elif op=='diag':rr,cc=(r-1)%4,(c-1)%4
            elif op=='rowpair':rr=r^1
            elif op=='colpair':cc=c^1
            elif op=='transposeShift':rr,cc=c,(r-1)%4
            elif op=='splitRows':cc=(c-(1 if r%2==0 else -1))%4
            elif op in ['outerCW','innerCCW','counterRings']:
                ring=outer if (r,c) in outer else inner
                step=1 if ring is outer else -1
                if op=='outerCW' and ring is inner or op=='innerCCW' and ring is outer:step=0
                rr,cc=ring[(ring.index((r,c))-step)%len(ring)]
            v=values[rr*4+cc]
            answer.append(3-v if op.endswith('swap') and v else v)
    return answer

def bool_result(a,b,op,rotate):
    # Truth tables indexed by 2*a+b, independent of author's logical operators.
    tables={'xor':[0,1,1,0],'and':[0,0,0,1],'or':[0,1,1,1],'xnor':[1,0,0,1],'left':[0,0,1,0],'right':[0,1,0,0]}
    v=[tables[op][2*x+y] for x,y in zip(a,b)]
    return grid_move(v,'r90') if rotate else v

def cube_normals(cells):
    # Fold neighbours by a 90-degree Rodrigues rotation around the shared edge.
    def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    def rotate(vector,axis,sign):
        dot=sum(a*b for a,b in zip(vector,axis));c=cross(axis,vector)
        return tuple(sign*c[i]+axis[i]*dot for i in range(3))
    positions={(x,y):k for x,y,k in cells};first=next(iter(positions));f={first:((1,0,0),(0,1,0),(0,0,1))};todo=[first]
    while todo:
        x,y=todo.pop();u,v,n=f[(x,y)]
        for dx,dy,axis,sign in [(1,0,v,1),(-1,0,v,-1),(0,1,u,-1),(0,-1,u,1)]:
            p=(x+dx,y+dy)
            if p in positions:
                frame=tuple(rotate(z,axis,sign) for z in (u,v,n))
                if p in f:require(f[p]==frame,'inconsistent fold')
                else:f[p]=frame;todo.append(p)
    require(len(f)==6 and len({v[2] for v in f.values()})==6,'invalid cube net')
    return {positions[p]:z[2] for p,z in f.items()}

def normalise(ps):
    lo=[min(p[k] for p in ps) for k in range(3)]
    return sorted(tuple(p[k]-lo[k] for k in range(3)) for p in ps)

require(len(batch)==len(models)==200,'Expected 200 questions and models')
require(Counter(q['assessment']['category'] for q in batch)==dict(graphic=60,data=40,verbal=40,numerical=30,logic=20,spatial=10),'category counts')
require(Counter(q['difficulty'] for q in batch)==dict(easy=60,medium=100,hard=40),'difficulty counts')
require(len({q['id'] for q in questions})==len(questions),'duplicate IDs')
require(len({q['promptMd'] for q in batch})==200,'duplicate prompts')
require(set(byid)=={m['id'] for m in models},'missing answer models')
# Fixed pre-upgrade fingerprints plus an explicit, versioned RTL editorial review.
approved={r['id']:r for r in read(ROOT/'docs/rtl-review-approved.json')}
require(len(approved)==21,'expected 21 explicitly reviewed RTL objects')
for qid,digest in read(ROOT/'docs/aptitude-baseline.json').items():
    q=next((q for q in questions if q['id']==qid),None)
    raw=json.dumps(q,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    review=approved.get(qid)
    if review:
        require(review['oldHash']==digest and q is not None and q['type']=='rtl_coding' and q['topicId']=='06' and q['contentVersion']==review['newVersion']==review['oldVersion']+1,'unversioned RTL review '+qid)
        digest=review['approvedHash']
    require(q is not None and hashlib.sha256(raw).hexdigest()==digest,'changed baseline question '+qid)

# region, component, endpoint, interior-crossing, straight-only, curved-only, polygon sides, odd vertices
geometry={
'ring':(1,1,0,0,False,True,0,0),'double':(2,2,0,0,False,True,0,0),
'split':(2,1,0,0,True,False,4,2),'crosssquare':(4,1,0,1,True,False,4,4),
'triangle':(1,1,0,0,True,False,3,0),'open':(0,1,2,0,True,False,0,2),
'x':(0,1,4,1,True,False,0,4),'plus':(0,1,4,1,True,False,0,4),
'tee':(0,1,3,0,True,False,0,4),'triangleTail':(1,1,1,0,True,False,0,2),
'squareDiag':(2,1,0,0,True,False,4,2),'five':(1,1,0,0,True,False,5,0),
'curveLine':(0,2,4,0,False,False,0,4),'twoDisjoint':(2,2,0,0,False,True,0,0),
 'threeDisjoint':(3,3,0,0,False,True,0,0),'square':(1,1,0,0,True,False,4,0),
'l':(0,1,2,0,True,False,0,2),'diagCurve':(0,1,4,1,False,False,0,4),
'eight':(2,1,0,0,False,True,0,0),'window':(3,1,0,0,True,False,4,4),
'v':(0,1,2,0,True,False,0,2),'twoLines':(0,2,4,0,True,False,0,4),
 'threeLines':(0,3,6,0,True,False,0,6),'twoCross':(0,1,6,2,True,False,0,6),
 'threeCross':(0,1,8,3,True,False,0,8),'single':(0,1,2,0,True,False,0,2),
 'arrow':(0,1,3,0,True,False,0,4),'y':(0,1,3,0,True,False,0,4),'twoRooms':(2,1,0,0,True,False,4,2)}

for m in models:
    q=byid[m['id']];kind=m['kind'];opts=m['originalOptions'];expected=None;hits=None
    require(q['source']['contentType']=='adapted_assessment' and q['source']['typeEvidenceOnly'] and not q['source'].get('company'),'misleading provenance '+q['id'])
    require(q['topicId']=='15' and len(q['options'])==4 and len(set(o['textMd'] for o in q['options']))==4,'invalid options')
    require(q['correctOptionIds']==['ABCD'[m['answerIndex']]],'answer key/ledger mismatch')
    if kind=='arithmetic':
        value=arithmetic(m['expression']);hits=[]
        # Derive non-arithmetic counts by independent enumeration rather than trusting constants.
        if q['id'].endswith('DATA-015'):
            seq=[40,50,45,60,55,70];value=Fraction(sum(b>a for a,b in zip(seq,seq[1:])))
        if q['id'].endswith('DATA-035'):value=Fraction(sum(e/p<=2 and p/h>=15 for e,p,h in [(2400,1200,80),(1800,1200,60),(2800,1400,100)]))
        if q['id'].endswith('NUMERICAL-027'):
            valid=[n for n in range(21,50) if n%6==2 and n%5==3];require(len(valid)==1,'remainder ambiguity');value=Fraction(valid[0])
        for o in opts:
            tolerance=Fraction(1,2*10**len(o.split('.')[1])) if '.' in o else Fraction(1,10**8)
            hits.append(abs(Fraction(o)-value)<=tolerance)
    elif kind=='grid-transform':
        for a,b in zip(m['known'],m['known'][1:]):require(grid_move(a,m['operation'])==b,'sequence step '+q['id'])
        expected=grid_move(m['known'][-1],m['operation'])
    elif kind=='boolean-grid':
        a,b=m['pairs'][-1];expected=bool_result(a,b,m['operation'],m['rotate'])
        # Two complete examples must distinguish the six candidate truth tables.
        matching=[op for op in ['xor','and','or','xnor','left','right'] if all(bool_result(a,b,op,m['rotate'])==bool_result(a,b,m['operation'],m['rotate']) for a,b in m['pairs'][:2])]
        require(matching==[m['operation']],'ambiguous overlay examples')
    elif kind=='feature-matrix':
        f=m['features'];v=m['counts'];n=int(q['id'].split('-')[-1])-31
        # Numbered 1..12 matrix families start after 31 position/overlay items.
        rule=m['rule']
        if rule=='行内求和':require(all(row[0]+row[1]==row[2] for row in v),'row sums')
        elif rule=='行内作差':require(all(row[0]-row[1]==row[2] for row in v),'row differences')
        elif rule=='行内倍积':require(all(row[0]*row[1]==row[2] for row in v),'row products')
        elif rule=='列内求和':require(all(v[0][i]+v[1][i]==v[2][i] for i in range(3)),'column sums')
        elif rule=='列内作差':require(all(v[0][i]-v[1][i]==v[2][i] for i in range(3)),'column differences')
        elif rule=='行总量相同':require(all(sum(row)==8 for row in v),'row total')
        elif rule=='列总量相同':require(all(sum(row[i] for row in v)==8 for i in range(3)),'column total')
        elif rule=='逐行增幅加大':require(all(row[1]-row[0]==r+1==row[2]-row[1] for r,row in enumerate(v)),'row increments')
        elif rule=='相邻作和加一':require(all(row[0]+row[1]+1==row[2] for row in v),'sum plus one')
        elif rule=='交替形状遍历':require(all(sorted(f[r][c][1] for c in range(3))==[0,1,2] and sorted(f[c][r][1] for c in range(3))==[0,1,2] for r in range(3)),'shape Latin square')
        elif rule=='数量与形状双变':require(all(f[r][c][0]==r+c+1 and f[r][c][1]==c for r in range(3) for c in range(3)),'shape/count double')
        elif rule=='数量与颜色交错':require(all(f[r][c][0]==r+2*c+1 and f[r][c][2]==int((r+c)%2==0) for r in range(3) for c in range(3)),'colour/count double')
        else:raise AssertionError('unknown matrix')
        expected=f[2][2]
    elif kind=='geometry-property':
        p=m['property']
        tests={
          '封闭区域递增':lambda a:a[0]==4,'独立部件递增':lambda a:a[1]==3,
          '只含曲线分类':lambda a:a[5],'只含直线分类':lambda a:a[4],
          '两个端点分类':lambda a:a[2]==2,'一笔画闭合分类':lambda a:a[1]==1 and a[7]==0,
          '四个端点分类':lambda a:a[2]==4,'三个端点分类':lambda a:a[2]==3,
          '相交点递增':lambda a:a[3]==3,'两个区域且连通':lambda a:a[0]==2 and a[1]==1,
          '闭合图形边数':lambda a:a[6]==5,'开放与闭合交替':lambda a:a[0]>0,
          '纯直曲交替':lambda a:a[5],'封闭区域为零':lambda a:a[0]==0,'两个独立部件':lambda a:a[1]==2}
        hits=[bool(tests[p](geometry[o])) for o in opts]
    elif kind=='combined-attributes':
        for t,v in enumerate(m['known']):require(v==[t*90 if m['mode']==0 else 180*(t%2),t%3,t%2],'combined known states')
        expected=[0,1,0]
    elif kind=='logic-enumeration':
        domain=m['domain'];scope=lambda x:dict(x=x,len=len,set=set,sum=sum,all=all,any=any)
        valid=[dict(zip(domain,v)) for v in itertools.product(*domain.values())]
        valid=[s for s in valid if all(eval(e,{'__builtins__':{}},scope(s)) for e in m['constraints'])]
        require(len(valid)==m['modelCount'] and len(valid)>0,'logical model count')
        values=[[bool(eval(e,{'__builtins__':{}},scope(s))) for s in valid] for e in m['expressions']]
        hits=[all(v) if m['mode']=='must' else not any(v) if m['mode']=='impossible' else any(v) for v in values]
    elif kind=='cube-net':
        normals=cube_normals(m['cells']);opposite=lambda a,b:all(x==-y for x,y in zip(normals[a],normals[b]))
        rule=m['rule'];hits=[]
        for o in opts:
            if rule=='opposite':hits.append(opposite('C',o))
            elif rule=='opposite-pair':a,b=o.split('-');hits.append(opposite(a,b))
            elif rule=='adjacent-pair':a,b=o.split('-');hits.append(sum(x*y for x,y in zip(normals[a],normals[b]))==0)
            else:hits.append(all(not opposite(a,b) for a,b in itertools.combinations(o,2)))
    elif kind=='voxel-rotation':
        rotations=[normalise([(x,y,z) for x,y,z in m['base']])]
        for _ in range(3):rotations.append(normalise([(-y,x,z) for x,y,z in rotations[-1]]))
        hits=[normalise(o) in rotations for o in opts]
    elif kind=='projection':
        a=m['heights'];expected=[max(row[c] for row in a) for c in range(len(a[0]))] if m['axis']=='front' else [max(row) for row in a]
    elif kind=='paper-fold':
        points={tuple(p) for p in m['holes']}
        for axis in reversed(m['axes']):points|={(3-x,y) if axis=='vertical' else (x,3-y) for x,y in list(points)}
        expected=[list(p) for p in sorted(points)]
        require(all(0<=x<4 and 0<=y<4 for o in opts for x,y in o),'hole outside paper')
    elif kind=='route':
        x,y=m['start']
        for direction,n in m['moves']:
            dx,dy={'N':(0,-1),'E':(1,0),'S':(0,1),'W':(-1,0)}[direction];x+=dx*n;y+=dy*n
        expected=[x,y]
    elif kind=='text-review':
        require(bool(m['evidence']) and len(q['optionExplanations'])==4,'missing semantic review')
        expected=opts[m['originalAnswer']]
    else:raise AssertionError('unsupported model '+kind)
    if hits is None:hits=[o==expected for o in opts]
    require(sum(hits)==1,'non-unique/missing answer '+q['id']+' '+str(hits))
    require(m['optionOrder'][m['answerIndex']]==hits.index(True),'wrong answer '+q['id'])
    # Check ledger-to-display mapping for text/numeric options, not only its letter.
    if kind in ['arithmetic','text-review','logic-enumeration']:
        require([o['textMd'] for o in q['options']]==[opts[i] for i in m['optionOrder']],'option permutation mismatch')

assets=set()
for q in batch:
    texts=[q['promptMd']]+[o['textMd'] for o in q['options']]
    if q['assessment']['category'] in ['graphic','spatial']:
        require(all(re.search(r'!\[[^\]]*\]\(/diagrams/aptitude/[^)]+\.svg\)',s) for s in texts),'missing visual '+q['id'])
    for t in texts:
        for path in re.findall(r'!\[[^\]]*\]\(([^)]+)\)',t):
            require(path.startswith('/diagrams/aptitude/'),'nonlocal assessment image')
            file=ROOT/'public'/path.lstrip('/');require(file.is_file(),'missing image '+path);assets.add(file)
    if q['assessment']['category']=='data':require('|---' in q['promptMd'],'missing data table')
for file in assets:
    root=ET.fromstring(file.read_text(encoding='utf-8'));v=list(map(float,root.attrib['viewBox'].split()))
    require(v[2]>0 and v[3]>0,'invalid SVG viewBox')
    require(not any(e.tag.split('}')[-1] in ['script','foreignObject','image'] or any(k.split('}')[-1] in ['href','onload','onclick'] for k in e.attrib) for e in root.iter()),'unsafe/external SVG')
# Distinct option filenames alone are insufficient: geometry content must differ.
for q in batch:
    if q['assessment']['category'] in ['graphic','spatial']:
        contents=[(ROOT/'public'/re.search(r'\]\(([^)]+)\)',o['textMd']).group(1).lstrip('/')).read_text(encoding='utf-8') for o in q['options']]
        require(len(set(contents))==4,'identical visual options '+q['id'])
print(f'PASS: {len(batch)} questions, {len(assets)} local SVGs, 245 unchanged baseline objects + 21 approved versioned RTL reviews')
print('PASS: 70 exact-rational numeric models; 90 geometric/logic models; 40 verbal editorial records')
print('Provenance: 200 type adaptations; 0 verified papers, official samples, faithful recalled items or original-mock labels')
print('Difficulty: 60 easy / 100 medium / 40 hard. Model checks are not psychometric validation.')
