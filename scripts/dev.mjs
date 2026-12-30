import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const backend = resolve(root, 'backend');
const frontend = resolve(root, 'frontend');
const vite = resolve(frontend, 'node_modules/vite/bin/vite.js');
const windows = process.platform === 'win32';
const venv = resolve(backend, '.venv', windows ? 'Scripts/python.exe' : 'bin/python');
const python = existsSync(venv) ? venv : windows ? 'python' : 'python3';
const demo = process.argv.includes('--demo');
const api = 'http://127.0.0.1:8000';
const env = { ...process.env, APP_ENV: 'local', BRANCH_SQLITE_DEMO: demo ? '1' : '0' };
if (demo) {
    env.DATABASE_URL = 'sqlite:///' + (process.env.BRANCH_DEMO_FILE || 'branch.db');
    env.PILOT_CODE = '';
}
const children = new Set();
let stopping = false;

function stop(code) {
    if (stopping) return;
    stopping = true;
    process.exitCode = code;
    for (const child of children) child.kill();
}

process.on('SIGINT', () => stop(0));
process.on('SIGTERM', () => stop(0));

function launch(command, args, cwd, environment) {
    const child = spawn(command, args, { cwd, env: environment, stdio: 'inherit' });
    children.add(child);
    return new Promise((done, fail) => {
        child.once('error', fail);
        child.once('close', (code) => {
            children.delete(child);
            if (code === 0 || stopping) done();
            else fail(new Error(args.join(' ') + ' exited with code ' + code));
        });
    });
}

const moduleRun = (...args) => launch(python, ['-m', ...args], backend, env);
try {
    if (!existsSync(vite)) throw new Error('Run npm ci --prefix frontend first.');
    console.log(demo ? 'Starting local SQLite demo' : 'Starting with configured PostgreSQL');
    await moduleRun('alembic', 'upgrade', 'head');
    if (!stopping && demo) await moduleRun('app.seed');
    if (!stopping) {
        moduleRun('uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000')
            .then(() => stop(0), () => stop(1));
        for (let attempt = 0; !stopping; attempt++) {
            if (attempt >= 80) throw new Error('FastAPI did not start on port 8000.');
            const res = await fetch(api + '/api/session', { signal: AbortSignal.timeout(500) }).catch(() => null);
            if (res?.ok) break;
            await new Promise(resolveWait => setTimeout(resolveWait, 250));
        }
        if (!stopping) await launch(process.execPath, [vite, 'dev', '--strictPort'], frontend, { ...process.env, API_TARGET: api });
        stop(0);
    }
} catch (error) {
    console.error(error.message);
    stop(1);
}
