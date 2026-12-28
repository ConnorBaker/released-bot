// Evaluate the production job conditions with GitHub's expression library. No workflow dispatch or credentials.
import { Parser, Lexer, Evaluator, data } from '@actions/expressions';
import { parse } from 'yaml';
import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { strict as assert } from 'node:assert';

const { jobs } = parse(readFileSync('.github/workflows/observe.yml', 'utf8'));
const gates = ['observation', 'indexing', 'integrity', 'verification', 'provenance'];
const F = 'failure', S = 'success', X = 'skipped';

// Expected statuses in gates order: P = pass, F = fail, - = skipped.
function check(label, want, {
    matrix = false, observed = S, integrity = S, planned = S, built = matrix ? S : X,
    merged = matrix ? S : X, valid = matrix ? S : X, verified = S, blocking = '0',
    observeResult = S, recordResult = matrix ? S : X, cancel = false,
    groups = matrix ? '["1","a"]' : '[]',
} = {}) {
    const needs = {
        observe: { result: observeResult, outputs: {
            observed, integrity, planned, groups, verification: matrix ? X : verified, blocking: matrix ? '' : blocking,
        } },
        index: { result: built },
        record: { result: recordResult, outputs: {
            merged, integrity: valid, verification: matrix ? verified : X, blocking: matrix ? blocking : '',
        } },
    };
    const context = JSON.parse(JSON.stringify({ needs, steps: { plan: { outputs: { groups } } } }), data.reviver);
    const cancelled = { name: 'cancelled', minArgs: 0, maxArgs: 0, call: () => new data.BooleanData(cancel) };
    function evaluate(code) {
        const expr = new Parser(new Lexer(code).lex().tokens, ['needs', 'steps'], [cancelled]).parse();
        return new Evaluator(expr, context, new Map([['cancelled', cancelled]])).evaluate().coerceString();
    }
    const expand = str => str.replace(/\$\{\{(.*?)\}\}/g, (_, body) => evaluate(body));
    const actual = gates.map(id => {
        const job = jobs[id];
        if (evaluate(job.if) !== 'true') return '-';
        assert.equal(job.steps.length, 1);
        const [step] = job.steps;
        const env = { PATH: process.env.PATH };
        for (const [key, val] of Object.entries(step.env ?? {})) env[key] = expand(val);
        const proc = spawnSync('bash', ['-e', '-c', expand(step.run)], { env });
        if (proc.error) throw proc.error;
        assert.ok([0, 1].includes(proc.status), `${id}: ${proc.stderr}`);
        return proc.status === 0 ? 'P' : 'F';
    }).join('');
    assert.equal(actual, want, label);
    assert.equal(evaluate(jobs.record.if), String(!cancel && matrix && observeResult === S), label + ' merge');
    assert.equal(evaluate(jobs.observe.steps.find(s => s.id === 'verify').if), String(!matrix), label + ' fast');
    console.log(label, actual);
}

check('clean fast', 'PPPPP');
check('clean matrix', 'PPPPP', { matrix: true });
check('new finding', 'PPPPF', { blocking: '1' });
check('outstanding matrix', 'PPPPF', { matrix: true, blocking: '8' });
check('collection + findings', 'FPPPF', { observed: F, blocking: '3' });
check('plan fail no groups', 'PFPPP', { planned: F, groups: '' });
check('schema drift, usable work', 'PFPPP', { matrix: true, planned: F });
check('partial build', 'PFPPF', { matrix: true, built: F, blocking: '1' });
check('incomplete deliveries', 'PFPPP', { matrix: true, merged: F });
check('invalid storage', 'P-F--', { integrity: F, planned: X, groups: '', verified: X, observeResult: F });
check('invalid index storage', 'PPF--', { matrix: true, valid: F, recordResult: F, verified: X });
check('fast verify crash', 'PPPF-', { verified: F, observeResult: F });
check('matrix verify crash', 'PPPF-', { matrix: true, verified: F, recordResult: F });
check('matrix setup fail', 'PF---', { matrix: true, merged: X, valid: X, verified: X, recordResult: F });
check('plan upload failure', 'PF---', {
    matrix: true, observeResult: F, merged: X, built: X, valid: X, verified: X, recordResult: X,
});
check('initial setup failure', '-----', { observed: X, integrity: X, planned: X, verified: X, groups: '', observeResult: F });
check('cancel', '-----', { cancel: true, matrix: true });

for (const job of [jobs.observe, jobs.record]) {
    const beforePush = job.steps.findIndex(s => s.id === 'integrity');
    const push = job.steps.findIndex(s => s.run?.includes('push-data'));
    assert.ok(beforePush >= 0 && beforePush < push);
    assert.match(job.steps[beforePush].run, /--storage-only --incremental --against/);
    assert.ok(!job.steps[beforePush]['continue-on-error']);
    assert.ok(!job.steps.find(s => s.id === 'verify')['continue-on-error']);
}
assert.ok(jobs.record.steps.some(s => s.uses?.startsWith('actions/download-artifact@') && s.with.name === 'plan'));
assert.match(jobs.record.steps.find(s => s.id === 'index').run, /--plan plan.json/);
