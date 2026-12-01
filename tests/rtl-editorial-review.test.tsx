import 'fake-indexeddb/auto';
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { readFileSync } from 'node:fs';
import { questions } from '../src/data/question-bank';
import { questionSchema } from '../src/domain/question-schema';
import { RichText } from '../src/components/QuestionContent';
import { guidanceFor, questionGuidance } from '../src/data/question-guidance';
import { LearningStore } from '../src/storage/learning-store';
import { validateBackup } from '../src/storage/backup-schema';
import { saveDraft, revealAnswer, selfGrade } from '../src/domain/practice';
import oldFixture from './fixtures/rtl-before-review.json';
import reviews from '../docs/rtl-review-approved.json';

const coding = questions.filter(q => q.type === 'rtl_coding');
const plain = (html: string) => html.replace(/<[^>]*>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&amp;/g, '&');

describe('Existing RTL editorial review', () => {
    it('reviews exactly the original 21 IDs, increments internal revisions and retains matching guidance', () => {
        expect(coding).toHaveLength(21);
        expect(new Set(coding.map(q => q.id))).toEqual(new Set(reviews.map(r => r.id)));
        expect(questions).toHaveLength(466);
        for (const row of reviews) {
            const q = coding.find(q => q.id === row.id)!;
            expect(q.contentVersion).toBe(row.oldVersion + 1);
            expect(q.contentVersion).toBe(row.newVersion);
            expect(q.topicId).toBe('06');
            expect(q.explanationMd).toContain('面试追问');
            if (questionGuidance.some(g => g.questionId === q.id)) expect(guidanceFor(q)).toBeDefined();
        }
    });
    it('syntax highlighting retains every displayed source character and copy text across all 21 modules', () => {
        for (const row of reviews) {
            const q = coding.find(q => q.id === row.id)!;
            const source = readFileSync(`rtl/reference/${row.module}.sv`, 'utf8').replaceAll('\r', '').trimEnd();
            const html = renderToStaticMarkup(<RichText text={q.referenceAnswerMd} copyCode/>);
            const code = html.match(/<code class="language-systemverilog">([\s\S]*?)<\/code>/)?.[1];
            expect(plain(code!)).toBe(source + '\n');
            expect(code).toContain('sv-keyword');
            expect(code).toContain('sv-comment');
            expect(html).toContain('复制代码');
            for (const line of source.split('\n')) {
                expect(line).not.toContain('\t');
                expect(line.length).toBeLessThanOrEqual(110);
                expect(line.match(/^ */)![0].length % 4).toBe(0);
            }
        }
    });
    it('keeps strings and comments intact and escapes HTML rather than injecting source', () => {
        const source = '// module <b> & "quoted"\ninitial $display("if // <tag>");\n/* always_ff\n   input */\n';
        const html = renderToStaticMarkup(<RichText text={'```systemverilog\n' + source + '```'}/>);
        const code = html.match(/<code class="language-systemverilog">([\s\S]*?)<\/code>/)![1];
        expect(plain(code)).toBe(source);
        expect(html).not.toContain('<tag>');
        expect(html).not.toContain('<b>');
        expect((code.match(/sv-comment/g) || []).length).toBe(2);
        expect((code.match(/sv-string/g) || []).length).toBe(1);
    });
    it('clarifies FIFO output timing, independent AXI channels and downstream reset release', () => {
        const get = (id: string) => coding.find(q => q.id === id)!;
        expect(get('ADAPTED-FOCUSED-RTL-FIFO-0001').promptMd).toContain('最早下一上升沿');
        expect(get('ADAPTED-INTEGRATION-AXIL-0001').promptMd).toContain('最早E4');
        expect(get('ORIGINAL-CDC-0005').promptMd).toContain('最早第三沿');
        expect(get('ADAPTED-FOCUSED-RTL-SEQ-0001').promptMd).toContain('不是仅由当前状态');
    });
    it('preserves an actual old reference snapshot, answer, notes and bookmark through new-version practice and backup restore', async () => {
        const old = questionSchema.parse(oldFixture);
        const current = coding.find(q => q.id === old.id)!;
        const store = new LearningStore(crypto.randomUUID());
        const restored = new LearningStore(crypto.randomUUID());
        try {
            let saved = await store.begin(old);
            saved = await store.change(old.id, saved, r => saveDraft(r, '旧版两级同步器答案\n    pipe <= 2\'b00;'));
            await store.change(old.id, saved, r => selfGrade(revealAnswer(r, new Date().toISOString(), true), 'good', new Date().toISOString()));
            await store.saveRecord('notes', old.id, '已有复位笔记');
            await store.saveRecord('bookmarks', old.id, true);
            expect((await store.begin(current)).round.snapshot.question).toEqual(old);
            expect((await store.begin(current, true)).round.snapshot.question).toEqual(current);
            const backup = validateBackup(JSON.parse(await store.exportJSON()));
            expect(backup.snapshots.map(s => s.question.contentVersion)).toEqual(expect.arrayContaining([old.contentVersion, current.contentVersion]));
            const historical = backup.snapshots.find(s => s.question.contentVersion === old.contentVersion)?.question;
            if (historical?.type !== 'rtl_coding') throw new Error('Missing historical RTL snapshot');
            expect(historical.referenceAnswerMd).toBe(oldFixture.referenceAnswerMd);
            await restored.applyImport(await restored.previewImport(backup, 'replace', questions.map(q => q.id)));
            const state = await restored.read();
            expect(state.data.events[0]).toMatchObject({questionId:old.id,answer:'旧版两级同步器答案\n    pipe <= 2\'b00;'});
            expect(state.data.records.find(r => r.namespace === 'notes')?.value).toBe('已有复位笔记');
            expect(state.data.records.find(r => r.namespace === 'bookmarks')?.value).toBe(true);
        } finally { await store.close(); await restored.close(); }
    });
});
