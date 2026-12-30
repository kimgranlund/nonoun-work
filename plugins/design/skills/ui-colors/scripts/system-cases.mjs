import { spawn } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { availableParallelism } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const generator = fileURLToPath(new URL('system.mjs', import.meta.url));

// Register requests before running a batch. Readers share a directory, never a
// parsed object. A modified generator or Math preload is a different experiment.
export function systemCases(tmp) {
  const jobs = new Map(), pending = [], active = new Set();
  let stopped;
  function add(name, request, script = generator, options = process.env.NODE_OPTIONS) {
    const key = JSON.stringify([script, options, request]);
    if (jobs.has(key)) return jobs.get(key);
    const out = join(tmp, name), rq = out + '.request.json';
    writeFileSync(rq, JSON.stringify(request));
    const job = { out, rq, script, options, stdout: '', stderr: '' };
    jobs.set(key, job);
    pending.push(job);
    return job;
  }

  // system.mjs starts generate.cjs for the tonal layer. On POSIX stop the
  // whole group we started. Always wait for close before removing the tree.
  function stop(reason) {
    if (stopped) return;
    stopped = reason;
    for (const child of active) {
      if (!child.pid) continue;
      try {
        if (process.platform === 'win32') child.kill();
        else process.kill(-child.pid, 'SIGTERM');
      } catch (err) { if (err.code !== 'ESRCH') throw err; }
    }
  }

  function generate(job) {
    return new Promise((resolve, reject) => {
      const child = spawn(process.execPath, [job.script, '--request', job.rq, '--out', job.out], {
        detached: process.platform !== 'win32', stdio: ['ignore', 'pipe', 'pipe'],
        env: { ...process.env, NODE_OPTIONS: job.options }
      });
      active.add(child);
      for (const stream of ['stdout', 'stderr']) {
        child[stream].setEncoding('utf8').on('data', chunk => { job[stream] += chunk; });
      }
      child.on('error', reject);
      child.on('close', (code, signal) => {
        active.delete(child);
        job.status = code;
        if (code === 0 || (code === 2 && job.expectInvalid)) resolve();
        else reject(new Error(`${job.out}: ${signal || 'exit ' + code} ${job.stderr}`));
      });
    });
  }

  async function worker() {
    while (!stopped && pending.length) {
      try { await generate(pending.shift()); }
      catch (err) { stop(err); }
    }
  }

  async function run() {
    const limit = Math.min(4, availableParallelism(), pending.length);
    await Promise.all(Array.from({ length: limit }, worker));
    if (stopped) throw stopped;
  }

  return { add, run, stop };
}
