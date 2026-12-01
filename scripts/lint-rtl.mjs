import { readFile, readdir, mkdir, writeFile } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';

const reviews = JSON.parse(await readFile('docs/rtl-review-approved.json', 'utf8'));
const questions = (await Promise.all((await readdir('src/data/questions')).filter(f => f.endsWith('.json')).map(async f => JSON.parse(await readFile(`src/data/questions/${f}`, 'utf8'))))).flat();
const coding = questions.filter(q => q.type === 'rtl_coding');
if (coding.length !== 21 || reviews.length !== coding.length || new Set(reviews.map(r => r.id)).size !== coding.length) throw new Error('RTL review inventory differs from current bank');
for (const row of reviews) {
    const q = coding.find(q => q.id === row.id);
    const source = await readFile(`rtl/reference/${row.module}.sv`, 'utf8');
    const shown = q?.referenceAnswerMd.match(/```systemverilog\s*\n([\s\S]*?)```/)?.[1];
    if (shown?.replaceAll('\r', '').trim() !== source.replaceAll('\r', '').trim()) throw new Error(`Displayed source differs: ${row.id}`);
    if (source.includes('\t') || source.includes('\\n') || source.split(/\r?\n/).some(line => line.length > 110 || (line.match(/^ */)[0].length % 4 !== 0))) throw new Error(`RTL layout regression: ${row.id}`);
    if (!source.includes(`module ${row.module}`) || !source.trimEnd().endsWith('endmodule')) throw new Error(`Incomplete reference module: ${row.id}`);
}
console.log('RTL content: 21 complete displayed modules match test sources; 4-space indentation and real newlines checked.');
const available = !spawnSync('verilator', ['--version'], { stdio: 'ignore' }).error;
if (!available) {
    if (!process.argv.includes('--if-available')) throw new Error('Verilator unavailable; HDL lint NOT executed.');
    console.log('SKIP Verilator: unavailable locally; CI executes strict lint.');
} else {
    await mkdir('.rtl-build/lint', { recursive: true });
    let warningCount = 0;
    const summary = [];
    for (const row of reviews) {
        const result = spawnSync('verilator', ['--lint-only', '-Wall', '-Wno-fatal', '--top-module', row.module, `rtl/reference/${row.module}.sv`], { encoding: 'utf8', timeout: 30000 });
        const log = `${result.stdout || ''}${result.stderr || ''}`;
        await writeFile(`.rtl-build/lint/${row.module}.log`, log);
        const warnings = [...log.matchAll(/%Warning-([A-Z0-9_]+):/g)].map(m => m[1]);
        warningCount += warnings.length;
        summary.push({module:row.module,warnings});
        // Deliberate unused protection signals and bounded integer-size conversions
        // remain visible; inferred latches, multiple drivers and loops block release.
        const critical = warnings.filter(w => ['LATCH', 'MULTIDRIVEN', 'UNOPTFLAT'].includes(w));
        if (result.error || result.status !== 0 || critical.length) throw new Error(`${row.module}: RTL lint failed\n${log}\n${result.error || ''}`);
        console.log(`${row.module}: lint PASS${warnings.length ? `; reviewed warnings ${warnings.join(', ')}` : ''}`);
    }
    if (process.env.GITHUB_STEP_SUMMARY) await writeFile(process.env.GITHUB_STEP_SUMMARY, '# RTL lint review\n\n21 displayed reference modules checked. LATCH / MULTIDRIVEN / UNOPTFLAT block release. Other warnings are listed, not hidden.\n\n|Module|Warnings|\n|---|---|\n' + summary.map(r => `|${r.module}|${r.warnings.join(', ') || 'None'}|`).join('\n') + '\n');
    console.log(`Verilator: 21 modules checked, ${warningCount} non-blocking warnings (not synthesis/CDC sign-off).`);
}
