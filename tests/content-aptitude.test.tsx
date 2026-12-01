import 'fake-indexeddb/auto';
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { questions } from '../src/data/question-bank';
import { topics } from '../src/data/topics';
import { questionSchema } from '../src/domain/question-schema';
import { buildAssessmentPaper, createMock, finishMock, saveMockAnswer } from '../src/domain/mock-session';
import { gradeAnswer } from '../src/domain/grading';
import { ReferenceAnswer, RichText, SourceDetails, sourceLabel } from '../src/components/QuestionContent';
import { LearningStore } from '../src/storage/learning-store';
import { validateBackup } from '../src/storage/backup-schema';
import { single } from './fixtures';

const batch = questions.filter(q => q.assessment);
const count = (values: string[]) => Object.fromEntries([...new Set(values)].map(v => [v, values.filter(x => x === v).length]));

describe('企业通用能力200题', () => {
  it('六类分布与难度、来源声明明确，不改变旧专题和题型数量', () => {
    expect(questions).toHaveLength(466);
    expect(count(batch.map(q => q.assessment!.category))).toEqual({ graphic:60, data:40, verbal:40, numerical:30, logic:20, spatial:10 });
    expect(count(batch.map(q => q.difficulty))).toEqual({ easy:60, medium:100, hard:40 });
    expect(new Set(batch.map(q => q.id)).size).toBe(200);
    expect(new Set(batch.map(q => q.promptMd)).size).toBe(200);
    expect(topics).toHaveLength(15);
    expect(questions.filter(q => q.type === 'rtl_coding')).toHaveLength(21);
    for (const q of batch) {
      expect(q.topicId).toBe('15');
      expect(q.source).toMatchObject({ contentType:'adapted_assessment', typeEvidenceOnly:true, questionFidelity:'topic_only_reconstruction', sourceClaimVerification:'checked' });
      expect(q.source.company).toBeUndefined();
      expect(sourceLabel(q)).toBe('测评题型改编｜非真题');
      expect(q.type).toBe('single_choice');
      if(q.type !== 'single_choice') throw new Error('Unexpected question type');
      for(const option of q.options) expect(gradeAnswer(q,[option.id])).toMatchObject({valid:true,isCorrect:q.correctOptionIds.includes(option.id)});
    }
  });
  it('所有题干、选项及解析经实际Markdown组件渲染，图形选项与材料使用本地资源', () => {
    for(const q of batch) {
      if(q.type !== 'single_choice') throw new Error('Unexpected question type');
      const prompt=renderToStaticMarkup(<RichText text={q.promptMd}/>);
      const options=q.options.map(o=>renderToStaticMarkup(<RichText text={o.textMd}/>));
      const explanation=renderToStaticMarkup(<ReferenceAnswer question={q}/>);
      expect(explanation).toContain('<strong>快速方法：</strong>');
      expect(explanation).not.toContain('**快速方法');
      expect(explanation).toContain('逐项判断');
      const source=renderToStaticMarkup(<SourceDetails question={q}/>);
      expect(source).toContain('查看题型参考资料');
      expect(source).toContain('未提供本题原题');
      if(['graphic','spatial'].includes(q.assessment!.category)) {
        for(const html of [prompt,...options]) expect(html).toContain('assessment-figure');
        expect(new Set(options).size).toBe(4);
      }
      if(q.assessment!.category==='data') expect(prompt).toContain('<table>');
      const html=[prompt,...options].join('');
      for(const match of html.matchAll(/src="([^"]+)"/g)) {
        expect(match[1]).not.toMatch(/^https?:/);
        const suffix=match[1].slice(match[1].indexOf('diagrams/')).split('?')[0];
        expect(existsSync(resolve('public',suffix))).toBe(true);
      }
    }
  });
  it('仅有题型证据时拒绝声称原题，旧快照保持兼容', () => {
    const q=batch[0];
    expect(questionSchema.safeParse({...q,source:{...q.source,questionFidelity:'verbatim_verified'}}).success).toBe(false);
    expect(questionSchema.safeParse({...q,source:{...q.source,typeEvidenceOnly:false}}).success).toBe(false);
    expect(questionSchema.safeParse(single).success).toBe(true);
  });
  it('固定三部分各抽10道，保持分区顺序、随机性与唯一性；缺题时明确报错', () => {
    const paper=buildAssessmentPaper(questions,()=>0.3);
    expect(paper).toHaveLength(30);
    expect(new Set(paper.map(q=>q.id)).size).toBe(30);
    for(const [i,category] of ['verbal','data','graphic'].entries()) expect(paper.slice(i*10,i*10+10).every(q=>q.assessment?.category===category)).toBe(true);
    expect(buildAssessmentPaper(questions,()=>0.8).map(q=>q.id)).not.toEqual(paper.map(q=>q.id));
    expect(()=>buildAssessmentPaper(questions.filter(q=>q.assessment?.category!=='data'))).toThrow('每类需要10道');
  });
  it('限时卷交卷才计分，30分钟到期后不可补答，题型元数据不影响旧判分流程', () => {
    const paper=buildAssessmentPaper(questions,()=>0.3);
    const created=createMock('aptitude-test',paper,'2026-11-30T12:00:00.000Z','2026-11-30T12:30:00.000Z');
    const q=paper[0];if(q.type!=='single_choice')throw new Error('Expected single choice');
    const saved=saveMockAnswer(created.session,created.session.questionKeys[0],q.correctOptionIds,'2026-11-30T12:01:00.000Z');
    expect(finishMock(saved,created.snapshots,'2026-11-30T12:02:00.000Z').events).toHaveLength(0);
    const finished=finishMock(saved,created.snapshots,'2026-11-30T12:30:01.000Z');
    expect(finished.session).toMatchObject({status:'expired',autoCorrect:1,autoTotal:30});
    expect(finished.session.unansweredKeys).toHaveLength(29);
    expect(()=>saveMockAnswer(saved,saved.questionKeys[1],['A'],'2026-11-30T12:30:00.000Z')).toThrow();
  });
  it('同一备份同时保存旧题和新题快照、收藏及笔记，保持schemaVersion 1',async()=>{
    const store=new LearningStore(crypto.randomUUID());
    try {
      await store.begin(single);
      await store.begin(batch[0]);
      await store.saveRecord('notes',single.id,'原有笔记');
      await store.saveRecord('bookmarks',batch[0].id,true);
      const backup=validateBackup(JSON.parse(await store.exportJSON()));
      expect(backup.schemaVersion).toBe(1);
      expect(backup.snapshots.find(s=>s.question.id===batch[0].id)?.question.assessment).toEqual(batch[0].assessment);
      expect(backup.snapshots.find(s=>s.question.id===single.id)?.question).toEqual(single);
      expect(backup.records.some(r=>r.id===single.id && r.namespace==='notes' && r.value==='原有笔记')).toBe(true);
    } finally {await store.close();}
  });
});

