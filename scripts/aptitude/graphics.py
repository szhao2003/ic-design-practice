from common import add,svg,image,text
import random,math,json

def grid(a,x=8,y=8,size=84):
    b='';s=size/4
    for r in range(4):
        for c in range(4):
            b+=f'<rect x="{x+c*s}" y="{y+r*s}" width="{s}" height="{s}" stroke="#d8e0eb"/>'
            if a[r*4+c]:b+=f'<circle cx="{x+(c+.5)*s}" cy="{y+(r+.5)*s}" r="{s*.28}" fill="{"#172b4d" if a[r*4+c]==1 else "white"}"/>'
    return b

def transform(a,op):
    out=[0]*16
    outer=[(0,0),(0,1),(0,2),(0,3),(1,3),(2,3),(3,3),(3,2),(3,1),(3,0),(2,0),(1,0)]
    inner=[(1,1),(1,2),(2,2),(2,1)]
    for i,v in enumerate(a):
        r,c=divmod(i,4);rr,cc=r,c;vv=v
        if op in ['r90','r90swap']:rr,cc=c,3-r
        if op=='r180':rr,cc=3-r,3-c
        if op=='r270':rr,cc=3-c,r
        if op in ['mh','mhswap']:rr,cc=r,3-c
        if op=='mv':rr,cc=3-r,c
        if op=='md':rr,cc=c,r
        if op=='ma':rr,cc=3-c,3-r
        if op=='right':rr,cc=r,(c+1)%4
        if op=='down':rr,cc=(r+1)%4,c
        if op=='diag':rr,cc=(r+1)%4,(c+1)%4
        if op=='rowpair':rr,cc=r^1,c
        if op=='colpair':rr,cc=r,c^1
        if op=='transposeShift':rr,cc=(c+1)%4,r
        if op in ['outerCW','innerCCW','counterRings']:
            ring=outer if (r,c) in outer else inner
            step=1 if ring==outer else -1
            if op=='outerCW' and ring==inner:step=0
            if op=='innerCCW' and ring==outer:step=0
            rr,cc=ring[(ring.index((r,c))+step)%len(ring)]
        if op=='splitRows':rr,cc=r,(c+(1 if r%2==0 else -1))%4
        if op.endswith('swap') and v:vv=3-v
        out[rr*4+cc]=vv
    return out

rules=[
('r90','顺时针四分之一转','整幅点阵每步绕中心顺时针旋转90°，颜色不变。','只跟踪一个角部黑点，确认方向后用白点复核。'),
('r180','半周旋转','每步绕中心旋转180°，相对角位置交换，颜色不变。','半周后行列都反向；不需要逐点量角。'),
('r270','逆时针四分之一转','每步逆时针旋转90°，黑白圆点跟随整体移动。','用偏离对称轴的点确定旋转方向。'),
('mh','左右镜像','每步关于竖直中线左右翻转，上下位置和颜色不变。','比较同一行两端，不把镜像当成旋转。'),
('mv','上下镜像','每步关于水平中线上下翻转，列位置不变。','镜像不改变列号，先检查这一不变量。'),
('md','主对角镜像','每步关于左上到右下的对角线翻转，行列互换。','对角线上的点不动，线外点交换行列。'),
('ma','副对角镜像','每步关于右上到左下的对角线翻转。','先找到保持不动的副对角线位置。'),
('right','循环横移','所有圆点每步向右移动一格，最右列循环到最左列。','先检查跨边界的点，判断是循环移位而非删点。'),
('down','循环纵移','所有圆点每步下移一格，最下行循环到最上行。','把行号按模4递增，列不变。'),
('diag','双轴平移','每步向右一格并向下一格，越过边界分别循环。','拆成横、纵两个独立的一格变化。'),
('r90swap','旋转与黑白交换','每步顺时针旋转90°，同时所有已存在圆点黑白互换，空格仍为空。','先定位置，再检查颜色，分两层排除。'),
('mhswap','镜像与黑白交换','每步左右镜像，同时黑白圆点互换，空格不变。','镜像确定目标格，颜色取反只针对圆点。'),
('outerCW','仅外圈前进','外圈圆点沿边框顺时针移动一格，中央四格保持不动。','用中央不动点排除整幅旋转，再跟外圈轨迹。'),
('innerCCW','仅内圈前进','中央四格中的点沿内圈逆时针移动一格，外圈保持不动。','分开检查内外圈，不能让角点跟着转。'),
('counterRings','内外圈反向','外圈沿边缘顺时针移动一格，内圈逆时针移动一格。','两个圈各选一个锚点，分别追踪方向。'),
('rowpair','相邻行交换','第1、2行交换，同时第3、4行交换，颜色和列不变。','先检查列固定，再识别成对交换，不是上下整幅翻转。'),
('colpair','相邻列交换','第1、2列交换，同时第3、4列交换，行和颜色不变。','成对交换只跨一格，外侧列不会跳到另一端。'),
('transposeShift','对角交换后下移','先将行列互换，再把结果下移一行，越界循环。','先测试纯转置，若差一行，再叠加循环下移。'),
('splitRows','奇偶行反向移动','从上往下数，奇数行每步向右一格，偶数行向左一格，均循环。','分别跟踪奇、偶行，不能对整幅用一个平移方向。'),
]
# Nineteen distinct position/colour operations, not nineteen changed initial numbers.
for n,(op,label,why,trick) in enumerate(rules,1):
    rng=random.Random(830+n);base=[0]*16
    for p,v in zip(rng.sample(range(16),6),[1,1,1,2,2,2]):base[p]=v
    known=[base]
    for _ in range(3):known.append(transform(known[-1],op))
    answer=transform(known[-1],op)
    alternatives=[]; causes=[]
    for other,otherlabel,_,_ in rules:
        candidate=transform(known[-1],other)
        if candidate!=answer and candidate not in alternatives:
            alternatives.append(candidate);causes.append(otherlabel)
        if len(alternatives)==3:break
    assert len(alternatives)==3
    path=svg(f'g-pos-{n}', ''.join(grid(a,10+i*112,25)+text(52+i*112,17,i+1) for i,a in enumerate(known))+text(500,70,'?',32),550,125)
    candidates=[answer]+alternatives
    opts=[image(svg(f'g-pos-{n}-o{j}',grid(a),100,100),'候选点阵') for j,a in enumerate(candidates)]
    q=add('graphic','位置-'+op,'黑白点阵续图 · '+str(n),'按同一条重复规则观察前四幅点阵，选择下一幅。只看圆点位置及黑白，网格线不参加规律。'+image(path,'从左到右四幅点阵，末尾待填'),opts,0,why+'将第四幅逐点按这条规则移动，就得到正确选项。还需检查黑点和白点两个集合，不能只凭一个点的位置作答。',['正确。位置和颜色均满足前四幅的同一规则。']+['错误。该图相当于对最后一幅使用“'+s+'”，与已给相邻图形的对应关系不符。' for s in causes],trick,['把镜像与旋转混淆，只检查单个锚点。','只匹配黑点，忽略白点或中央不动部分。'],dict(kind='grid-transform',operation=op,known=known,originalOptions=candidates))

# Boolean overlay: examples identify the operator; some tasks transform the overlay too.
def combine(a,b,op):
    return [int((x!=y) if op=='xor' else (x and y) if op=='and' else (x or y) if op=='or' else (x==y) if op=='xnor' else (x and not y) if op=='left' else (y and not x)) for x,y in zip(a,b)]
ops=[('xor','去同存异','两图同一格只有一图为黑时保留黑；两图同黑或同白都变白。'),('and','只留共同黑格','同一格两图都黑才保留黑，其余为白。'),('or','保留任意黑格','同一格只要至少一图为黑就涂黑，两图都白才留白。'),('xnor','相同格涂黑','同一格两图颜色相同就涂黑，颜色不同就留白；共同白格也要变黑。'),('left','只留左图独有','左图黑而右图白才保留黑，共同黑格及右图独有均留白。'),('right','只留右图独有','右图黑而左图白才保留黑，共同黑格及左图独有均留白。')]
for n in range(12):
    op,label,why=ops[n%6]; rotate=n>=6;rng=random.Random(1010+n)
    pairs=[]
    for _ in range(3):pairs.append(([rng.randrange(2) for i in range(16)],[rng.randrange(2) for i in range(16)]))
    def result(a,b,operation):
        v=combine(a,b,operation)
        return transform(v,'r90') if rotate else v
    answer=result(*pairs[2],op);candidates=[answer];causes=[]
    for other,lab,_ in ops:
        v=result(*pairs[2],other)
        if v not in candidates:candidates.append(v);causes.append(lab)
        if len(candidates)==4:break
    assert len(candidates)==4
    body=''
    for row,(a,b) in enumerate(pairs):
        y=20+row*112;body+=grid(a,15,y)+text(125,y+48,'⊕',22)+grid(b,155,y)+text(270,y+48,'=',24)
        body+=grid(result(a,b,op),300,y) if row<2 else text(342,y+48,'?',30)
    path=svg('g-bool-'+str(n+1),body,410,350)
    opts=[image(svg(f'g-bool-{n+1}-o{j}',grid(a),100,100),'候选黑白点阵') for j,a in enumerate(candidates)]
    add('graphic','叠加-'+op+('-转向' if rotate else ''),'图形运算规则识别 · '+str(n+1),'前两行示范同一种黑白格运算。⊕只表示待识别的运算，不预先规定为异或。第三行也用同一规则，选择结果。'+('每行结果在格运算后还统一顺时针转90°。' if rotate else '')+'空白格记为白，黑点格记为黑。'+image(path,'三行黑白格运算，前两行有结果，第三行待填'),opts,0,why+('完成逐格运算后，再整体顺时针旋转90°。' if rotate else '')+'先用前两行的共同黑格、独有黑格及共同白格核验规则，再用于第三行。',['正确。逐格检查三类位置均符合两行示范。']+['错误。按“'+c+'”处理了颜色，会在至少一类重合位置得到不同结果。' for c in causes],'先找一格两图同黑，再找一格仅一图黑，用两类位置快速区分运算。',['机械把⊕当作异或符号，未用示范核验。','漏看共同白格，或漏做题定的转向。'],dict(kind='boolean-grid',operation=op,rotate=rotate,pairs=pairs,originalOptions=candidates))

# Twelve matrix/count relations: spatial rows, columns and two attributes change differently.
def feature_cell(value,x=8,y=8,size=92):
    count,shape,fill=value
    out=''
    for i in range(count):
        xx=x+15+(i%3)*28; yy=y+16+(i//3)*28
        color='#172b4d' if fill else 'white'
        if shape==0:out+=f'<circle cx="{xx}" cy="{yy}" r="8" fill="{color}"/>'
        elif shape==1:out+=f'<rect x="{xx-8}" y="{yy-8}" width="16" height="16" fill="{color}"/>'
        else:out+=f'<path d="M{xx} {yy-9} L{xx+9} {yy+8} L{xx-9} {yy+8} Z" fill="{color}"/>'
    return out

matrix_defs=[
('行内求和',[[1,2,3],[2,3,5],[1,4,5]],'每行第三格的元素数等于前两格之和。',5),
('行内作差',[[5,2,3],[7,3,4],[8,2,6]],'每行第一格数减第二格数等于第三格数。',6),
('行内倍积',[[1,3,3],[2,2,4],[2,3,6]],'每行第三格数等于前两格数相乘。',6),
('列内求和',[[1,2,3],[2,1,2],[3,3,5]],'每列底格数等于上两格数相加。',5),
('列内作差',[[7,6,8],[2,3,2],[5,3,6]],'每列顶格数减中格数等于底格数。',6),
('行总量相同',[[1,3,4],[2,4,2],[3,1,4]],'每行元素总数都为8。',4),
('列总量相同',[[2,1,4],[3,5,1],[3,2,3]],'每列元素总数都为8。',3),
('逐行增幅加大',[[1,2,3],[1,3,5],[1,4,7]],'各行从左到右的增量分别固定为1、2、3。',7),
('相邻作和加一',[[1,2,4],[2,3,6],[3,4,8]],'每行第三格数=第一格数+第二格数+1。',8),
('交替形状遍历',[[1,1,1],[1,1,1],[1,1,1]],'每行每列圆、方、三角各出现一次，最后缺方形。',1),
('数量与形状双变',[[1,2,3],[2,3,4],[3,4,5]],'向右数量加1、形状圆→方→三角循环；每行都从圆开始。',5),
('数量与颜色交错',[[1,3,5],[2,4,6],[3,5,7]],'向右数量加2；颜色在每行黑白黑与白黑白之间交替。',7),
]
for n,(name,counts,why,answercount) in enumerate(matrix_defs,1):
    vals=[]
    for r in range(3):
        line=[]
        for c in range(3):
            shape=(r+c)%3 if n==10 else c%3 if n==11 else 0
            fill=(r+c)%2==0 if n==12 else True
            line.append((counts[r][c],shape,int(fill)))
        vals.append(line)
    correct=vals[2][2]
    candidates=[correct]
    possible=[(answercount, (correct[1]+1)%3,correct[2]),(max(1,answercount-1),correct[1],correct[2]),(min(9,answercount+1),correct[1],correct[2]),(answercount,correct[1],1-correct[2])]
    for v in possible:
        if v not in candidates:candidates.append(v)
        if len(candidates)==4:break
    body=''
    for r in range(3):
        for c in range(3):
            x=c*115+8;y=r*115+8;body+=f'<rect x="{x}" y="{y}" width="105" height="105" stroke="#9baec8"/>'
            body+=text(x+52,y+60,'?',30) if (r,c)==(2,2) else feature_cell(vals[r][c],x+5,y+5)
    opts=[image(svg(f'g-mat-{n}-o{j}',feature_cell(v),110,110),'候选元素组合') for j,v in enumerate(candidates)]
    add('graphic','九宫格-'+name,'九宫格缺图 · '+str(n),'观察九宫格，选择右下角应填图形。各格元素互不重叠；数量、形状和颜色均可能参与规律。'+image(svg('g-mat-'+str(n),body,355,355),'九宫格右下角缺失'),opts,0,why+f'因此缺格需要{correct[0]}个'+['圆','方形','三角形'][correct[1]]+('黑色元素。' if correct[2] else '白色元素。')+'先检查两条完整行或列，再用未完成行列交叉验证，不只看最后两格。',['正确。数量、形状、颜色同时与完整行列相容。']+['错误。该图为'+str(v[0])+'个'+['圆','方形','三角形'][v[1]]+('黑色' if v[2] else '白色')+'元素，至少一项与前两行/列规律不一致。' for v in candidates[1:]],'将每格先记成“数量、形状、颜色”，每次只检查一个维度。',['看到元素相似就只数数量，忽略形状。','只验证一行，未检查相同规则能否解释另一完整行。'],dict(kind='feature-matrix',rule=name,counts=counts,features=vals,originalOptions=candidates))

# Seventeen topology, classification and combined attribute tasks. All real SVGs.
def shape(kind):
    drawings={
    'ring':'<circle cx="52" cy="52" r="32"/>',
    'double':'<circle cx="52" cy="52" r="35"/><circle cx="52" cy="52" r="17"/>',
    'split':'<rect x="20" y="20" width="64" height="64"/><path d="M20 52 H84"/>',
    'crosssquare':'<rect x="20" y="20" width="64" height="64"/><path d="M20 52 H84 M52 20 V84"/>',
    'triangle':'<path d="M52 16 L88 82 H16 Z"/>',
    'open':'<path d="M20 20 H84 V84 H20"/>',
    'x':'<path d="M20 20 L84 84 M20 84 L84 20"/>',
    'plus':'<path d="M20 52 H84 M52 20 V84"/>',
    'tee':'<path d="M20 20 H84 M52 20 V84"/>',
    'triangleTail':'<path d="M52 16 L88 82 H16 Z M52 16 V6"/>',
    'squareDiag':'<rect x="20" y="20" width="64" height="64"/><path d="M20 20 L84 84"/>',
    'five':'<path d="M52 10 L92 39 L77 87 H27 L12 39 Z"/>',
    'curveLine':'<path d="M20 80 Q52 0 84 80 M20 90 H84"/>',
    'twoDisjoint':'<circle cx="28" cy="52" r="18"/><circle cx="77" cy="52" r="18"/>',
    'threeDisjoint':'<circle cx="22" cy="52" r="13"/><circle cx="52" cy="52" r="13"/><circle cx="82" cy="52" r="13"/>',
    'square':'<rect x="20" y="20" width="64" height="64"/>',
    'l':'<path d="M20 20 V84 H84"/>',
    'diagCurve':'<path d="M16 84 L84 16 M16 16 Q84 16 84 84"/>',
    'eight':'<circle cx="52" cy="30" r="22"/><circle cx="52" cy="74" r="22"/>',
    'window':'<rect x="16" y="16" width="72" height="72"/><path d="M16 40 H88 M16 64 H88"/>',
    }
    return drawings[kind]

draw={'ring': '<circle cx="52" cy="52" r="32"/>',
 'double': '<circle cx="52" cy="52" r="35"/><circle cx="52" cy="52" r="17"/>',
 'split': '<rect x="20" y="20" width="64" height="64"/><path d="M20 52 H84"/>',
 'crosssquare': '<rect x="20" y="20" width="64" height="64"/><path d="M20 52 H84 M52 20 V84"/>',
 'triangle': '<path d="M52 16 L88 82 H16 Z"/>',
 'open': '<path d="M20 20 H84 V84 H20"/>',
 'x': '<path d="M20 20 L84 84 M20 84 L84 20"/>',
 'plus': '<path d="M20 52 H84 M52 20 V84"/>',
 'tee': '<path d="M20 20 H84 M52 20 V84"/>',
 'triangleTail': '<path d="M52 16 L88 82 H16 Z M52 16 V6"/>',
 'squareDiag': '<rect x="20" y="20" width="64" height="64"/><path d="M20 20 L84 84"/>',
 'five': '<path d="M52 10 L92 39 L77 87 H27 L12 39 Z"/>',
 'curveLine': '<path d="M20 80 Q52 0 84 80 M20 90 H84"/>',
 'twoDisjoint': '<circle cx="28" cy="52" r="18"/><circle cx="77" cy="52" r="18"/>',
 'threeDisjoint': '<circle cx="22" cy="52" r="13"/><circle cx="52" cy="52" r="13"/><circle cx="82" cy="52" r="13"/>',
 'square': '<rect x="20" y="20" width="64" height="64"/>',
 'l': '<path d="M20 20 V84 H84"/>',
 'diagCurve': '<path d="M16 84 L84 16 M16 16 Q84 16 84 84"/>',
 'eight': '<circle cx="52" cy="30" r="22"/><circle cx="52" cy="74" r="22"/>',
 'window': '<rect x="16" y="16" width="72" height="72"/><path d="M16 40 H88 M16 64 H88"/>',
 'v': '<path d="M16 20 L52 84 L88 20"/>',
 'twoLines': '<path d="M20 20 H84 M20 84 H84"/>',
 'threeLines': '<path d="M20 20 H84 M20 52 H84 M20 84 H84"/>',
 'twoCross': '<path d="M10 25 H94 M32 10 V90 M72 10 V90"/>',
 'threeCross': '<path d="M10 52 H94 M28 10 V90 M52 10 V90 M76 10 V90"/>',
 'single': '<path d="M18 52 H86"/>',
 'arrow': '<path d="M15 52 H85 L65 32 M85 52 L65 72"/>',
 'y': '<path d="M52 52 L20 16 M52 52 L84 16 M52 52 V90"/>',
 'twoRooms': '<path d="M18 18 H86 V86 H18 Z M18 52 H86"/>'}

classifications=[('封闭区域递增',
  ['ring', 'split', 'window'],
  'crosssquare',
  '封闭区域数依次为1、2、3，下一幅应为4。',
  ['double', 'triangle', 'open'],
  '闭合区域按被线完全围住的小区域计算，不把外部无限区域计入。'),
 ('独立部件递增', ['ring', 'twoDisjoint'], 'threeDisjoint', '互不接触的连通部件从1个到2个，下一幅应为3个。', ['double', 'eight', 'plus'], '相切的两圈是一个连通部件，分离的圆才各算一个。'),
 ('只含曲线分类',
  ['ring', 'double', 'twoDisjoint'],
  'threeDisjoint',
  '示例图的线条都为曲线，候选中三个分离圆也只有曲线。',
  ['square', 'curveLine', 'diagCurve'],
  '分类看构成线型，不看圆的个数。'),
 ('只含直线分类', ['triangle', 'square', 'five'], 'l', '示例都只含直线段；L形也是纯直线，不要求封闭。', ['ring', 'curveLine', 'diagCurve'], '直曲属性和是否封闭是两个独立维度。'),
 ('两个端点分类', ['l', 'open'], 'v', '示例均为一条不断开且不闭合的折线，各有两个端点。V形也是两个端点。', ['ring', 'plus', 'tee'], '从一端沿线走到另一端，不把普通转角当端点。'),
 ('一笔画闭合分类',
  ['ring', 'square', 'triangle'],
  'eight',
  '每幅均连通且所有顶点度数为偶数，可一笔画完并回到起点；相切双圆也满足。',
  ['x', 'plus', 'tee'],
  '交点要当顶点，偶数度可进可出；不要把相切双圆当两幅图。'),
 ('四个端点分类', ['x', 'plus'], 'twoLines', 'X和十字都有四个线端；两条分离线段也有四个端点，分类只看端点数。', ['l', 'tee', 'threeLines'], '题目按共有特征分类，端点不包括线段中间的交点。'),
 ('三个端点分类', ['tee', 'arrow'], 'y', 'T形、箭头各有三个端点；Y形也有三个端点，普通拐角和分叉点不算端点。', ['triangleTail', 'plus', 'v'], '先数度为1的线端，别把交汇点计成端点。'),
 ('相交点递增',
  ['single', 'plus', 'twoCross'],
  'threeCross',
  '直线的内部交点数依次0、1、2，下一图为3。只数内部穿越相交，不计线端。',
  ['x', 'tee', 'twoLines'],
  '逐条找横线与竖线的内部交点，不能把端点也当穿越。'),
 ('两个区域且连通',
  ['split', 'squareDiag'],
  'twoRooms',
  '两示例都是一个连通部件，内部有两个有界区域，双房间方框也满足这两项。',
  ['double', 'threeDisjoint', 'open'],
  '先判连通性再数区域，同心双圈虽然分出两个区域却不连通。'),
 ('闭合图形边数', ['triangle', 'square'], 'five', '封闭多边形的边数从3增到4，下一幅为5条边。', ['open', 'squareDiag', 'ring'], '一条边必须是多边形边界的直线段，内部对角线不另增多边形边数。'),
 ('开放与闭合交替', ['ring', 'open', 'triangle', 'l'], 'square', '是否闭合按“闭合、开放、闭合、开放”交替，下一幅须闭合。', ['v', 'tee', 'single'], '先看边界能否围成区域，不把图形名称作为规律。'),
 ('纯直曲交替',
  ['ring', 'square', 'double', 'triangle'],
  'twoDisjoint',
  '线型按“纯曲线、纯直线、纯曲线、纯直线”交替，下一幅须纯曲线。',
  ['five', 'open', 'curveLine'],
  '曲直混合不等于纯曲线。'),
 ('封闭区域为零', ['open', 'l', 'plus'], 'v', '示例均没有围出有界区域，V形同样没有闭合区域。', ['triangle', 'split', 'ring'], '线条交叉未必形成封闭区域，十字交点不围出面。'),
 ('两个独立部件',
  ['twoDisjoint', 'twoLines'],
  'curveLine',
  '两示例均有两个互不接触的连通部件，弧线与下方横线也是两部分。',
  ['eight', 'plus', 'threeDisjoint'],
  '先按是否接触分组件，再数形状，不是数圆的数量。')]

wrong_details=[
['同心圆只有2个有界区域，不是4个。','三角形只有1个有界区域。','开口折线没有有界区域。'],
['同心双圆是2个连通部件，不是3个。','相切双圆整体连通，只有1个部件。','十字线连通，只有1个部件。'],
['方框只含直线。','弧线加横线是曲直混合。','对角线与曲线也是曲直混合。'],
['圆只含曲线。','弧线加横线含曲线。','对角线配曲线仍含曲线。'],
['闭合圆没有端点。','十字有4个端点。','T形有3个端点。'],
['X形有4个奇度顶点，不能一笔闭合。','十字有4个奇度顶点。','T形有4个奇度顶点，不能一笔回到起点。'],
['L形只有2个端点。','T形只有3个端点。','三条分离线有6个端点。'],
['三角带尾只有1个度为1的端点。','十字有4个端点。','V形只有2个端点。'],
['X形只有1个内部交点。','T形相接在端点，不是内部穿越交点。','两平行线没有交点。'],
['双圈有2个区域，但有2个连通部件。','三圆有3个区域及3个连通部件。','开口折线没有有界区域。'],
['开口图不是封闭多边形。','方框边界仍只有4边，对角线不改变外边界。','圆不由直线边构成。'],
['V形开放。','T形开放，没有封闭区域。','单线段开放。'],
['五边形是纯直线。','开口折线是纯直线。','弧线加直线是混合线型，不是纯曲线。'],
['三角形围出1个区域。','分隔方框围出2个区域。','圆围出1个区域。'],
['相切双圆只有1个连通部件。','十字只有1个连通部件。','三个分离圆有3个连通部件。']]
for n,(name,examples,correct,why,wrong,trick) in enumerate(classifications,1):
    candidates=[correct]+wrong
    body=''.join('<g transform="translate('+str(i*115+4)+',18)">'+draw[k]+'</g>' for i,k in enumerate(examples))
    sequence=n in [1,2,9,11,12,13]
    if sequence:body+=text(len(examples)*115+45,70,'?',30)
    opts=[image(svg(f'g-attr-{n}-o{j}',draw[k],106,106),'候选线条图形') for j,k in enumerate(candidates)]
    add('graphic','属性-'+name,('线条图形续图 · ' if sequence else '线条图形分类 · ')+str(n),('按图形的简单属性变化，选择下一幅。' if sequence else '下列示例共有同一种几何属性，选择同样满足该属性的图形。')+'线条交叉处视为连接；外框以外的空白不计区域。'+image(svg('g-attr-'+str(n),body,len(examples)*115+100,130),'待判断的图形示例'),opts,0,why+'本题比较图形的结构属性，不要求图形形状完全相同。应先将每个示例化成该属性的计数或类别，再比较候选，不能凭外观相似挑选。',['正确。'+why]+['错误。'+d for d in wrong_details[n-1]],trick,['把线条交点、端点或封闭区域混为同一计数。','只凭形状相似选图，忽略题目要求的结构属性。'],dict(kind='geometry-property',property=name,examples=examples,originalOptions=candidates))

# Two combined tasks complete 60: both placement and element shape must be tracked.
for n in range(2):
    body='';states=[]
    for t in range(4):
        angle=t*90 if n==0 else (0 if t%2==0 else 180)
        shapeid=t%3;fill=t%2
        states.append((angle,shapeid,fill))
        s=feature_cell((1,shapeid,fill),65,10)
        body+=f'<g transform="translate({t*110},0)"><g transform="rotate({angle},52,52)">{s}</g></g>'
    target=(0,1,0) # stage 4 wraps angle and colour; shape cycles to square.
    def render(v):a,s,f=v;return f'<g transform="rotate({a},52,52)">{feature_cell((1,s,f),65,10)}</g>'
    alternatives=[target,(90,1,0),(0,0,0),(0,1,1)]
    opts=[image(svg(f'g-multi-{n}-o{j}',render(v),106,106),'候选位置形状组合') for j,v in enumerate(alternatives)]
    why=('图形位置每步顺时针转90°，形状圆→方→三角→圆循环，颜色白黑交替。' if n==0 else '图形位置在右上与左下之间交替，形状按圆→方→三角循环，颜色白黑交替。')+'第五幅应回右上、方形、白色。三个维度要同时符合，位置对但颜色或形状错仍应排除。'
    add('graphic','多重-'+str(n),'多重规律 · '+('点位与元素' if n==0 else '位置与外观'),'前四幅同时改变位置、形状和颜色，选择第五幅。'+image(svg('g-multi-'+str(n),body+text(490,55,'?',30),540,115),'四幅位置形状颜色组合图'),opts,0,why,['正确。三个维度同时匹配第五步。','错误。位置提前或滞后了90°，不是第五步的右上。','错误。形状未按三种形状循环到方形。','错误。第五步应白色，不能保留上一幅的黑色。'],'把每幅写成“位置/形状/颜色”三行，分别续推后再合并。',['只抓到一种变化就直接选。','把白黑变化当成形状变化，漏掉独立循环。'],dict(kind='combined-attributes',mode=n,known=states,originalOptions=alternatives))
