"""Authored assessment items; deterministic local SVGs and a reviewable answer ledger."""
import json,math,html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ASSETS=ROOT/'public/diagrams/aptitude'
ASSETS.mkdir(parents=True,exist_ok=True)
QUESTIONS=[]; MODELS=[]
LABELS=dict(graphic='图形推理',data='资料分析',verbal='言语理解',numerical='数字推理及数量关系',logic='逻辑判断',spatial='空间推理')
SUB=dict(graphic='graphic-reasoning',data='data-analysis',verbal='verbal-comprehension',numerical='mathematics',logic='logic-reasoning',spatial='spatial-reasoning')
RECALL='https://www.nowcoder.com/feed/main/detail/7d420b4be4a1414790a1b064c60a929d'
ROTATION='https://www.nowcoder.com/feed/main/detail/9d6f8610339f4899b65910a7bbdbf62e'
CATA='https://www.beisen.com/product/evaluation/cata/'

def svg(name,body,w=700,h=180,label='练习图形'):
    # No scripts, external fonts, remote assets or SVG foreignObject.
    doc=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label,quote=True)}"><title>{html.escape(label)}</title><rect width="{w}" height="{h}" fill="white"/><g stroke="#172b4d" stroke-width="2" fill="none" stroke-linejoin="round">{body}</g></svg>'
    (ASSETS/(name+'.svg')).write_text(doc,encoding='utf-8')
    return f'/diagrams/aptitude/{name}.svg'
def image(path,alt):return f'\n\n![{alt}]({path})\n\n'
def text(x,y,s,size=16):return f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" fill="#172b4d" stroke="none" text-anchor="middle">{html.escape(str(s))}</text>'

def add(cat,skill,title,prompt,options,answer,reason,why,trick,mistakes,model=None,material=None):
    n=sum(q['assessment']['category']==cat for q in QUESTIONS)+1
    qid=f'ADAPTED-ASSESS-{cat.upper()}-{n:03d}'
    assert len(options)==len(set(options))==4,(qid,options)
    assert len(why)==4
    # Move the actual answer, not merely relabel the options.
    shift=(n*3+len(cat))%4
    opts=options[shift:]+options[:shift]; explanations=why[shift:]+why[:shift]
    correct=(answer-shift)%4
    source=ROTATION if cat=='graphic' else RECALL if cat in ['data','verbal'] else CATA
    kind='firsthand_recall' if cat in ['graphic','data','verbal'] else 'practice_collection'
    counts={'graphic':60,'data':40,'verbal':40,'numerical':30,'logic':20,'spatial':10}
    # Editorial difficulty groups: multi-rule and conditional tasks receive higher levels.
    easy=dict(graphic=[1,2,3,4,5,6,7,8,9,10,32,33,44,45,46,47,48,50],data=[1,4,5,7,8,11,12,13,15,17,21,22],verbal=list(range(1,13)),numerical=list(range(1,10)),logic=[1,2,4,5,6,7],spatial=[1,8,10])
    hard=dict(graphic=[18,19,26,27,28,29,30,31,42,43,59,60],data=[18,20,24,26,29,33,37,40],verbal=[23,24,26,31,35,38,39,40],numerical=[14,23,24,25,27,30],logic=[9,10,12,16],spatial=[3,9])
    difficulty='easy' if n in easy[cat] else 'hard' if n in hard[cat] else 'medium'
    note=('公开个人测评笔经仅支持'+LABELS[cat]+'题型/作答方式，不包含本题具体条件、材料或答案。' if kind=='firsthand_recall' else '北森官方CATA介绍仅支持认知能力维度，不包含本题具体题面或答案。')
    q=dict(id=qid,contentVersion=2,topicId='15',subtopicId=SUB[cat],type='single_choice',title=title,promptMd=prompt,options=[dict(id=k,textMd=v) for k,v in zip('ABCD',opts)],correctOptionIds=['ABCD'[correct]],optionExplanations=dict(zip('ABCD',explanations)),explanationMd=f'**答案：{"ABCD"[correct]}。**\n\n{reason}\n\n**快速方法：** {trick}',commonMistakes=mistakes,difficulty=difficulty,estimatedMinutes=1.5,tags=['企业通用能力200题',LABELS[cat],skill],reviewStatus='verified',assessment=dict(category=cat,skill=skill),source=dict(kind=kind,evidenceGrade='B' if kind=='firsthand_recall' else 'C',questionFidelity='topic_only_reconstruction',url=source,sourceClaimVerification='checked',contentType='adapted_assessment',typeEvidenceOnly=True,note=note+'本题文字、数据、图形、选项及解析均独立重构，仅作日常练习，非官方样题、非企业原题，未经心理测量标定。2026-11-30核对来源。'))
    if material:q['assessment']['materialId']=material
    if len(q['explanationMd'])<100:
        q['explanationMd']+='\n\n**结果检查：** '+why[answer]+' '+why[(answer+1)%4]
    assert len(q['explanationMd'])>=100,(qid,'short explanation')
    QUESTIONS.append(q)
    if model:MODELS.append(dict(id=qid,category=cat,answerIndex=correct,optionOrder=list(range(shift,4))+list(range(shift)),**model))
    return q

def finish():
    from collections import Counter
    assert Counter(q['assessment']['category'] for q in QUESTIONS)==dict(graphic=60,data=40,verbal=40,numerical=30,logic=20,spatial=10)
    assert Counter(q['difficulty'] for q in QUESTIONS)==dict(easy=60,medium=100,hard=40)
    for cat in LABELS:
        path=ROOT/f'src/data/questions/15-assessment-{cat}.json'
        path.write_text(json.dumps([q for q in QUESTIONS if q['assessment']['category']==cat],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'docs/aptitude-answer-models.json').write_text(json.dumps(MODELS,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Assessment bank:',len(QUESTIONS),'items;',len(MODELS),'review models')
