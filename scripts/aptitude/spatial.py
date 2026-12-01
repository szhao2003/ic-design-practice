from common import add,svg,image,text
from collections import deque

def net_svg(cells):
    return ''.join(f'<rect x="{20+x*44}" y="{20+y*44}" width="44" height="44"/>'+text(42+x*44,49+y*44,k,20) for (x,y),k in cells.items())

def neg(v):return tuple(-t for t in v)
def fold(cells):
    start=next(iter(cells)); frames={start:((1,0,0),(0,1,0),(0,0,1))};q=deque([start])
    while q:
        p=q.popleft();u,v,n=frames[p]
        for dx,dy,f in [(1,0,(neg(n),v,u)),(-1,0,(n,v,neg(u))),(0,1,(u,neg(n),v)),(0,-1,(u,n,neg(v)))]:
            t=(p[0]+dx,p[1]+dy)
            if t in cells and t not in frames:frames[t]=f;q.append(t)
    return {cells[p]:f[2] for p,f in frames.items()}

nets=[{(1,0):'A',(0,1):'B',(1,1):'C',(2,1):'D',(1,2):'E',(1,3):'F'},
      {(0,0):'A',(1,0):'B',(1,1):'C',(2,1):'D',(2,2):'E',(3,2):'F'},
      {(1,0):'A',(0,1):'B',(1,1):'C',(2,1):'D',(2,2):'E',(3,2):'F'},
      {(0,0):'A',(1,0):'B',(2,0):'C',(1,1):'D',(1,2):'E',(1,3):'F'}]
for i,cells in enumerate(nets):
    normals=fold(cells);assert len(set(normals.values()))==6,(i,normals)
    opposite={k:next(t for t in normals if normals[t]==neg(n)) for k,n in normals.items()}
    if i==0:
        target='C';good=opposite[target];candidates=[good]+[k for k in normals if k not in [good,target]][:3]
        rule='opposite';reason=f'C与{good}折后法向相反，处于相对面。其余候选都与C共享一条棱，不能作为相对面。'
        prompt='将展开图折成正方体，字母均在外侧。哪个面与C面相对？'
    elif i==1:
        target='A';adj=[k for k in normals if k not in [target,opposite[target]]]
        candidates=[adj[0]+'-'+adj[1],target+'-'+opposite[target],adj[0]+'-'+opposite[adj[0]],adj[2]+'-'+opposite[adj[2]]]
        # Ensure the selected pair actually shares an edge.
        if normals[adj[0]]==neg(normals[adj[1]]):candidates[0]=target+'-'+adj[0]
        assert len(set(candidates))==4
        rule='adjacent-pair';reason='正方体两面相邻时法向垂直，相对时法向相反。正确候选的两面法向垂直，另三项各包含一对相对面，不可能共棱。'
        prompt='展开图折成正方体后，哪一组两个面可以共用一条棱？'
    elif i==2:
        keys=list(normals);good=next(a+b+c for a in keys for b in keys for c in keys if a<b<c and all(normals[x]!=neg(normals[y]) for x,y in [(a,b),(a,c),(b,c)]))
        bad=[]
        for a in keys:
            b=opposite[a];c=next(t for t in keys if t not in [a,b]);s=''.join(sorted([a,b,c]))
            if s not in bad:bad.append(s)
        candidates=[good]+bad[:3];rule='corner-triple';reason='同一个顶点上的三面必须两两相邻，不能包含相对面。正确三面各来自三组相对面中的一面；其余三项都包含一组相对面。'
        prompt='折叠后，哪三个面可能在同一个顶点相交？选项中的顺序不表示观察方向。'
    else:
        target='D';good=opposite[target];candidates=[target+'-'+good]+[target+'-'+k for k in normals if k not in [target,good]][:3];rule='opposite-pair';reason=f'D与{good}分居相对面，不共棱；其他候选中的D与另一面相邻。展开图上距离近远不能直接替代折叠后的邻接关系。'
        prompt='折成正方体后，哪一组面不共用棱？'
    opts=[]
    for j,s in enumerate(candidates):
        opts.append(image(svg(f's-net-{i}-o{j}',text(75,55,s,28),150,90),'候选面标记'))
    add('spatial',['相对面','相邻面','顶点三面','共棱判断'][i],'正方体展开图 · '+['相对面','相邻面','共顶点','不共棱'][i],prompt+image(svg('s-net-'+str(i),net_svg(cells),225,225),'带字母的正方体展开图'),opts,0,reason+'可先固定一面朝前，把左右上下相邻格依次转90°，每次记录朝向；核对六面朝向均不重复。',['正确。'+reason]+['错误。'+('此面与C相邻，并非相对。' if i==0 else '这组含相对面，不能共棱。' if i==1 else '该三面中存在相对面，无法共顶点。' if i==2 else '这两面相邻，能够共用一条棱。') for _ in range(3)],'先找三组相对面，再用“相对面不能相邻、不能共顶点”排除。',['把平面上隔一格直接当成空间相对面。','忽略折叠方向，只按字母顺序推断。'],dict(kind='cube-net',cells=[[x,y,k] for (x,y),k in cells.items()],rule=rule,originalOptions=candidates))

# Isometric blocks: all cubes are rendered locally, rear cubes first.
def iso(points):
    body=''
    def poly(p,fill):return '<polygon points="'+' '.join(f'{x},{y}' for x,y in p)+f'" fill="{fill}"/>'
    for x,y,z in sorted(points,key=lambda p:(p[0]+p[1],p[2])):
        cx=100+(x-y)*23;cy=120+(x+y)*12-z*26
        top=[(cx,cy-26),(cx+23,cy-14),(cx,cy-2),(cx-23,cy-14)]
        body+=poly(top,'#e5edf8')+poly([top[1],top[2],(cx,cy+24),(cx+23,cy+12)],'#a8bdd9')+poly([top[2],top[3],(cx-23,cy+12),(cx,cy+24)],'#c7d5e8')
    return body
base=[(0,0,0),(1,0,0),(2,0,0),(0,1,0),(0,0,1)]
rotation=lambda p:(p[1],-p[0],p[2])
def normalize(ps):
    lo=[min(p[k] for p in ps) for k in range(3)]
    return sorted(tuple(p[k]-lo[k] for k in range(3)) for p in ps)
candidates=[normalize([rotation(p) for p in base]),[(0,0,0),(1,0,0),(2,0,0),(3,0,0),(0,0,1)],[(0,0,0),(1,0,0),(0,1,0),(1,1,0),(0,0,1)],[(0,0,0),(1,0,0),(0,1,0),(0,0,1),(0,0,2)]]
add('spatial','立体旋转','积木绕竖轴旋转','下图由5个单位立方体组成。仅绕竖直轴旋转，不翻倒、不拆块，哪一个候选可能由原图得到？各图完整显示全部方块。'+image(svg('s-rotation',iso(base),220,210),'五块积木原图'),[image(svg(f's-rotation-o{i}',iso(p),220,210),'候选积木结构') for i,p in enumerate(candidates)],0,'正确图是原结构绕竖轴转90°。原结构的底层有一个长为3的直臂及一个长为2的短臂，二层单块位于两臂交点。其余候选分别改变了底层最长臂、底层连接方式或最大高度，不能靠竖轴旋转产生。',['正确。逐块坐标经(x,y,z)→(y,−x,z)后，再整体平移即可重合。','错误。底层出现连续4块直臂，原图最长只有3块。','错误。底层是2×2方阵，原图底层是长短臂L形。','错误。高度达到3层，原图最多2层。'],'先比层数和底层轮廓，再追踪顶层块落在什么位置。',['用平面轮廓相似代替逐层检查。','把移动单块当作整体旋转。'],dict(kind='voxel-rotation',base=base,originalOptions=candidates))

def view(heights):
    return ''.join(f'<rect x="{15+x*32}" y="{130-(z+1)*32}" width="32" height="32" fill="#dce7f5"/>' for x,h in enumerate(heights) for z in range(h))
for i,heights in enumerate([[[1,2,0],[3,1,2]],[[2,1],[0,3],[1,1]]]):
    front=[max(row[x] for row in heights) for x in range(len(heights[0]))];side=[max(row) for row in heights]
    correct=front if i==0 else side
    options=[correct,list(reversed(correct)),[h+1 if j==0 else h for j,h in enumerate(correct)],[max(1,h-1) for h in correct]]
    assert len({tuple(v) for v in options})==4
    body=''.join(f'<rect x="{40+x*48}" y="{30+y*48}" width="48" height="48"/>'+text(64+x*48,61+y*48,h,22) for y,row in enumerate(heights) for x,h in enumerate(row))+text(110,210,'FRONT ↑',18)+text(250,95,'← RIGHT',16)
    add('spatial','正投影-'+str(i),'高度图与'+('主视图' if i==0 else '右视图'),'下图是积木从上方看的高度表：数字为该格连续堆叠的单位方块数，0表示空格，所有方块均放在同一水平底面。FRONT箭头所示一侧是前方；RIGHT所示一侧是右方。'+('从前方观察，投影从左到右按表格列顺序。' if i==0 else '从右方观察，候选图从左到右按表格从上到下的行顺序（后→前）排列。')+'遮挡后只看各列最高高度，选择正确正投影。'+image(svg('s-view-'+str(i),body,320,230),'积木高度表与观察方向'),[image(svg(f's-view-{i}-o{j}',view(v),150,150),'候选正投影') for j,v in enumerate(options)],0,'正投影沿视线合并重叠列，轮廓高度取最大值而不是求和。'+('逐列取两行最大值' if i==0 else '逐行取每行各列最大值')+'，得到'+str(correct)+'。所有柱从同一底面画起，没有悬空块，因此该轮廓完整决定本题选项。',['正确。轮廓逐列高度为'+str(correct)+'。']+['错误。候选高度为'+str(v)+'，与沿观察方向取最大值后的轮廓不同。' for v in options[1:]],'正视求每列最大值，侧视求每行最大值；先确认图中约定的左右顺序。',['把前后叠加的高度相加。','在没有确认观察方向时擅自左右翻转。'],dict(kind='projection',heights=heights,axis='front' if i==0 else 'right',originalOptions=options))

for i in range(2):
    holes=[(0,0)] if i==0 else [(0,0),(1,0)]
    # 4×4 paper, right half folded left; second case additionally bottom up.
    def unfold(h):
        s=set(h)
        s|={(3-x,y) for x,y in list(s)}
        if i:s|={(x,3-y) for x,y in list(s)}
        return sorted(s)
    correct=unfold(holes)
    bad1=sorted(set(holes));bad2=sorted({(x,3-y) for x,y in holes}|set(holes));bad3=sorted({(x,(y+1)%4) for x,y in correct})
    candidates=[correct,bad1,bad2,bad3]
    def paper(points):
        return ''.join(f'<rect x="{12+x*24}" y="{12+y*24}" width="24" height="24"/>' for y in range(4) for x in range(4))+''.join(f'<circle cx="{24+x*24}" cy="{24+y*24}" r="5" fill="#172b4d"/>' for x,y in points)
    body=paper(holes)+text(185,38,'RIGHT → LEFT',15)+(text(185,70,'BOTTOM → TOP',15) if i else '')+text(185,102,'PUNCH ●',15)
    add('spatial','折纸对称-'+str(i),'折叠打孔 · '+('一次折叠' if i==0 else '两次折叠'),'正方形纸按图示4×4小格定位，先沿竖直中线把右半向左折。'+('再沿水平中线把下半向上折。' if i else '')+'在折后纸的图示黑点位置贯穿所有纸层打孔（黑点均为小格中心），再完全展开。图示网格仍使用原纸坐标，未保留的半面只是定位参照。选择孔位图。'+image(svg('s-fold-'+str(i),body,280,125),'折叠方向与打孔位置'),[image(svg(f's-fold-{i}-o{j}',paper(p),125,125),'候选展开孔位') for j,p in enumerate(candidates)],0,'展开一次折痕要将已有孔关于该折痕镜像。竖折令列坐标x映射到3−x'+('；横折再令行坐标y映射到3−y' if i else '')+'。孔均不在折线上，每个独立孔会得到'+('4' if i else '2')+'个对称位置。正确位置为'+str(correct)+'（零起始列、行），注意两次反射需要作用于全部已有孔。',['正确。孔位同时满足所有展开折痕的镜像关系。','错误。只保留打孔所在层的孔，没有反射到其他纸层。','错误。把竖直折痕的左右反射误成上下反射，或漏掉左右反射。','错误。孔整体向下错了一格，未按折痕对应格中心。'],'按折叠的逆序，每展开一次就复制并镜像已有的全部孔。',['两次折叠只复制一次。','把镜像误作平移或旋转。'],dict(kind='paper-fold',holes=holes,axes=['vertical','horizontal'] if i else ['vertical'],originalOptions=candidates))

# Spatial locations with explicit fixed axes and a real grid.
path=[(1,1),(1,0),(3,0),(3,2)]
def map_svg(p):
    return ''.join(f'<rect x="{15+x*30}" y="{15+y*30}" width="30" height="30"/>' for y in range(4) for x in range(4))+text(30+30*p[0],36+30*p[1],'●',20)+text(75,153,'N ↑   E →',16)
end=(3,2);candidates=[end,(3,0),(0,2),(2,3)]
add('spatial','固定坐标与转向','机器人路径与固定方位','俯视方格中每格边长1。机器人从黑点出发，初始面向北：前进1格，右转90°并前进2格，再右转90°并前进2格。北向上、东向右固定不变。哪个图的黑点是终点？'+image(svg('s-route',map_svg((1,1)),150,165),'机器人起点方格图'),[image(svg(f's-route-o{i}',map_svg(p),150,165),'候选终点') for i,p in enumerate(candidates)],0,'以左上格为(0,0)，向东列加1、向南行加1。起点(1,1)，北行到(1,0)，右转朝东到(3,0)，再右转朝南到(3,2)。转向改变机器人朝向，不会改变图纸的北方。',['正确。三段位移合成为东2、南1，终点(3,2)。','错误。只完成了北行和东行，漏掉最后南行2格。','错误。把第二次右转误为向西，东西位移发生反向。','错误。交换了行列坐标，导致终点落在(2,3)。'],'分开记录“当前朝向”和“固定网格坐标”，每段结束更新一次。',['随机器人旋转整张地图。','把格数与经过的网格线条数混淆。'],dict(kind='route',start=[1,1],moves=[['N',1],['E',2],['S',2]],originalOptions=candidates))
